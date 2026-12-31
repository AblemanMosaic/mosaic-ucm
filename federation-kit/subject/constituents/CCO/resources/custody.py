"""Deterministic reference transitions for one versioned output, entirely in memory."""

PROFILE = "versioned-output.v1"
BINDING = ("actor", "epoch", "expected_version", "new_version")
STEP_FIELDS = {
    "acquire": {"until_tick"},
    "release": {"epoch"},
    "write": {"epoch", "expected_version", "new_version", "attempt", "ack"},
    "reconcile": {"attempt", "witness"},
}
PENDING_PREMISE = (
    "A terminal provider attempt record bound to the provider, resource, attempt, "
    "actor, epoch, expected predecessor, and proposed version."
)


def _fields(value, names, path):
    if not isinstance(value, dict) or set(value) != set(names):
        raise ValueError(f"{path} requires exactly {', '.join(sorted(names))}")


def _word(value, path):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{path} must be a nonempty, trimmed string")


def _number(value, path, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{path} must be an integer >= {minimum}")


def _validate(case):
    _fields(case, {"abi", "profile", "resource", "steps"}, "request")
    if case["abi"] != "cco.resource.v1" or case["profile"] != PROFILE:
        raise ValueError("unsupported versioned output ABI or profile")
    resource = case["resource"]
    _fields(resource, {"id", "provider", "initial_version", "grants"}, "resource")
    for name in ("id", "provider", "initial_version"):
        _word(resource[name], f"resource.{name}")
    if not isinstance(resource["grants"], list):
        raise ValueError("resource.grants must be a list")
    for i, grant in enumerate(resource["grants"]):
        path = f"resource.grants[{i}]"
        _fields(grant, {"actor", "from_tick", "until_tick"}, path)
        _word(grant["actor"], path + ".actor")
        _number(grant["from_tick"], path + ".from_tick")
        _number(grant["until_tick"], path + ".until_tick", grant["from_tick"] + 1)
    if not isinstance(case["steps"], list) or not case["steps"]:
        raise ValueError("steps must be a nonempty list")
    previous_tick = 0
    for i, step in enumerate(case["steps"]):
        path = f"steps[{i}]"
        if not isinstance(step, dict) or not isinstance(step.get("op"), str) or step["op"] not in STEP_FIELDS:
            raise ValueError(f"{path} has an unknown operation")
        _fields(step, STEP_FIELDS[step["op"]] | {"op", "tick", "actor"}, path)
        _number(step["tick"], path + ".tick", previous_tick)
        previous_tick = step["tick"]
        for name in ("actor", "attempt", "expected_version", "new_version"):
            if name in step:
                _word(step[name], path + "." + name)
        if "epoch" in step:
            _number(step["epoch"], path + ".epoch", 1)
        if step["op"] == "acquire":
            _number(step["until_tick"], path + ".until_tick", step["tick"] + 1)
        if step["op"] == "write" and step["ack"] not in ("received", "lost"):
            raise ValueError(f"{path}.ack requires received or lost")
        if step["op"] == "reconcile" and step["witness"] is not None:
            witness = step["witness"]
            _fields(witness, {"kind", "provider", "resource", "attempt", "result", *BINDING}, path + ".witness")
            for name in ("provider", "resource", "attempt", "actor", "expected_version", "new_version"):
                _word(witness[name], path + ".witness." + name)
            _number(witness["epoch"], path + ".witness.epoch", 1)
            if witness["kind"] != "terminal-attempt-record" or witness["result"] not in ("COMMITTED", "NOT_COMMITTED"):
                raise ValueError(f"{path}.witness requires a terminal provider attempt result")


class _Trace:
    def __init__(self, resource):
        self.resource = resource
        self.version = resource["initial_version"]
        self.version_source = "/resource/initial_version"
        self.versions = {self.version: self.version_source}
        self.lease = None
        self.lease_source = None
        self.expirations = {}
        self.epoch = 0
        self.attempts = {}
        self.pending = None

    def run_step(self, i, step):
        self.path = f"/steps/{i}"
        self.evidence = [self.path]
        if self.lease is not None and step["tick"] >= self.lease["until_tick"]:
            self.expirations[self.lease["epoch"]] = (self.lease["actor"], self.lease_source)
            self.lease = None
        action = getattr(self, step["op"])
        decision = action(step)
        return dict(decision, step=i, operation=step["op"])

    def finding(self, code, disposition, missing_premise=None, **extra):
        return dict(code=code, disposition=disposition, evidence=list(dict.fromkeys(self.evidence)),
                    missing_premise=missing_premise, **extra)

    def grant(self, step):
        for i, grant in enumerate(self.resource["grants"]):
            if grant["actor"] == step["actor"] and grant["from_tick"] <= step["tick"] < grant["until_tick"]:
                self.evidence.append(f"/resource/grants/{i}")
                return True
        self.evidence.append("/resource/grants")
        return False

    def acquire(self, step):
        if not self.grant(step):
            return self.finding("AUTHORITY_DENIED", "REFUSED")
        if self.lease is not None:
            self.evidence.append(self.lease_source)
            return self.finding("CUSTODY_CONFLICT", "REFUSED")
        self.epoch += 1
        self.lease = dict(actor=step["actor"], epoch=self.epoch, until_tick=step["until_tick"])
        self.lease_source = self.path
        return self.finding("ACQUIRED", "SATISFIED", epoch=self.epoch)

    def custody_failure(self, step):
        if self.lease is None:
            expired = self.expirations.get(step["epoch"])
            if expired and expired[0] == step["actor"]:
                self.evidence.append(expired[1])
                return self.finding("CUSTODY_EXPIRED", "REFUSED")
            if self.lease_source is not None:
                self.evidence.append(self.lease_source)
            return self.finding("NO_CURRENT_CUSTODY", "REFUSED")
        self.evidence.append(self.lease_source)
        if self.lease["actor"] != step["actor"]:
            return self.finding("CUSTODY_CONFLICT", "REFUSED")
        if self.lease["epoch"] != step["epoch"]:
            return self.finding("STALE_EPOCH", "REFUSED")
        return None

    def release(self, step):
        if not self.grant(step):
            return self.finding("AUTHORITY_DENIED", "REFUSED")
        failure = self.custody_failure(step)
        if failure is not None:
            return failure
        self.lease = None
        self.lease_source = self.path
        return self.finding("RELEASED", "SATISFIED", epoch=step["epoch"])

    def historical(self, record, operation):
        result = record["decision"]
        self.evidence.extend(result["evidence"])
        if operation == "write" and result["code"] == "RECONCILED_NOT_COMMITTED":
            return self.finding("WRITE_NOT_COMMITTED", "REFUSED", replayed=True)
        if operation == "reconcile":
            code = "RECONCILED_COMMITTED" if record["committed"] else "RECONCILED_NOT_COMMITTED"
            return self.finding(code, "SATISFIED", replayed=True)
        return self.finding(result["code"], result["disposition"], result["missing_premise"],
                            replayed=True)

    def pending_finding(self):
        self.evidence.append(self.attempts[self.pending]["source"])
        return self.finding("PENDING_RECONCILIATION", "HELD", PENDING_PREMISE,
                            pending_attempt=self.pending)

    def confirm_version(self, new_version):
        self.version = new_version
        self.version_source = self.path
        self.versions[new_version] = self.path

    def write(self, step):
        attempt = step["attempt"]
        binding = {key: step[key] for key in BINDING}
        record = self.attempts.get(attempt)
        if record is not None:
            self.evidence.append(record["source"])
            if record["binding"] != binding:
                return self.finding("ATTEMPT_ID_CONFLICT", "REFUSED")
            if record["decision"] is not None:
                # Reading an already settled decision does not request a new mutation.
                return self.historical(record, "write")
            if attempt == self.pending:
                return self.pending_finding()
        if record is None:
            record = {"binding": binding, "source": self.path, "decision": None, "committed": None}
            self.attempts[attempt] = record
        if not self.grant(step):
            decision = self.finding("AUTHORITY_DENIED", "REFUSED")
            record.update(decision=decision, committed=False)
            return decision
        failure = self.custody_failure(step)
        if failure is not None:
            record.update(decision=failure, committed=False)
            return failure
        if self.pending is not None:
            # Another attempt might already have changed the head.
            return self.pending_finding()
        self.evidence.append(self.version_source)
        if self.version != step["expected_version"]:
            decision = self.finding("STALE_PREDECESSOR", "REFUSED")
        elif step["new_version"] in self.versions:
            self.evidence.append(self.versions[step["new_version"]])
            decision = self.finding("VERSION_REUSED", "REFUSED")
        elif step["ack"] == "lost":
            # Both outcomes remain possible. A later matching terminal record settles the branch.
            self.pending = attempt
            record["source"] = self.path
            return self.pending_finding()
        else:
            self.confirm_version(step["new_version"])
            decision = self.finding("WRITE_COMMITTED", "SATISFIED")
        record.update(decision=decision, committed=(decision["code"] == "WRITE_COMMITTED"))
        return decision

    def reconcile(self, step):
        attempt = step["attempt"]
        record = self.attempts.get(attempt)
        if record is None:
            return self.finding("UNKNOWN_ATTEMPT", "HELD", "A previously recorded write with this attempt identity.")
        self.evidence.append(record["source"])
        if step["actor"] != record["binding"]["actor"]:
            return self.finding("AUTHORITY_DENIED", "REFUSED")
        witness = step["witness"]
        if witness is not None:
            expected = dict(record["binding"], provider=self.resource["provider"],
                            resource=self.resource["id"], attempt=attempt)
            self.evidence.extend(["/resource/provider", "/resource/id", self.path + "/witness"])
            if any(witness[key] != value for key, value in expected.items()):
                return self.finding("WITNESS_MISMATCH", "HELD", PENDING_PREMISE)
        if record["decision"] is not None:
            if witness is not None and record["committed"] != (witness["result"] == "COMMITTED"):
                self.evidence.extend(record["decision"]["evidence"])
                return self.finding("WITNESS_CONFLICT", "HELD", "Resolution of incompatible terminal outcomes for this attempt.")
            return self.historical(record, "reconcile")
        if self.pending != attempt:
            return self.finding("NO_PENDING_ATTEMPT", "REFUSED")
        if witness is None:
            return self.pending_finding()
        committed = witness["result"] == "COMMITTED"
        self.pending = None
        if committed:
            self.confirm_version(record["binding"]["new_version"])
        else:
            # A terminal negative establishes that the previous confirmed head survived.
            self.version_source = self.path
        code = "RECONCILED_COMMITTED" if committed else "RECONCILED_NOT_COMMITTED"
        decision = self.finding(code, "SATISFIED")
        record.update(decision=decision, committed=committed)
        return decision

    def observer_state(self):
        return {"resource": self.resource["id"], "provider": self.resource["provider"],
                "version": self.version if self.pending is None else None, "last_confirmed_version": self.version,
                "last_epoch": self.epoch, "custody": self.lease, "pending_attempt": self.pending}


def evaluate(case):
    """Replay a complete, ordered, single-resource trace without external writes."""
    _validate(case)
    trace = _Trace(case["resource"])
    outcomes = [trace.run_step(i, step) for i, step in enumerate(case["steps"])]
    return {"outcomes": outcomes, "final_state": trace.observer_state()}
