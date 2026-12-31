"""Read and check the immutable v1 workbench interpretation editions."""

import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from verify import (canonical, check_sources, digest, pointer, require,
                    validate_coordinates)


# These are commitments to the exact manifest bytes. A revision adds an entry.
EDITION_ROOTS = {
    'r001': 'f08ce26ffb279c367e8889a5008bfe688b453f331694307ed69b222fc64cdf41',
    'r002': 'fb34169eb5f0a25e18cbadec7248f45b3c3e0916f4f47a004acb2eac29739f21',
}
FORMAT = 'cco.judgment-edition.v1'
BINDINGS = ('contract/profile.json', 'evidence/catalog.json', 'evidence/observations.json',
            'fixtures/T2.json', 'fixtures/T4.json', 'fixtures/T6.json')


def content_digest(value):
    """SHA-256 over canonical sorted-key, compact, UTF-8 JSON without a terminator."""
    return digest(canonical(value).encode('utf-8'))


def _locked(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, f'edition constituent digest mismatch: {path.name}')
    return raw


def _manifest(root, selector):
    if selector in EDITION_ROOTS:
        name = selector
    else:
        key = selector.removeprefix('sha256:') if isinstance(selector, str) else None
        name = next((n for n, h in EDITION_ROOTS.items() if h == key), None)
        require(name is not None, f'unknown judgment edition {selector!r}')
    raw = _locked(root / 'ontology_editions' / (name + '.json'), EDITION_ROOTS[name])
    manifest = json.loads(raw)
    require(manifest['format'] == FORMAT and manifest['id'] == name, 'unrecognized edition format')
    return manifest


def list_editions(root):
    """List exact edition coordinates. Opening an edition also verifies its inputs."""
    result = []
    for name in sorted(EDITION_ROOTS):
        manifest = _manifest(Path(root), name)
        entry = {key: manifest[key] for key in ('id', 'parent', 'closure_sha256',
                                                'rule_sha256', 'evidence_sha256')}
        result.append(dict(entry, digest=EDITION_ROOTS[name]))
    return result


def _load_inputs(root, manifest):
    directory = root / 'ontology_editions'
    blobs = {name: _locked(directory / name, sha)
             for name, sha in manifest['constituents'].items()}
    with ZipFile(BytesIO(blobs['turn-a-inputs.zip'])) as archive:
        require(sorted(archive.namelist()) == sorted(BINDINGS), 'unrecognized frozen input roster')
        originals = {name: archive.read(name) for name in BINDINGS}
    inputs = {name: json.loads(raw) for name, raw in originals.items()}
    spec = json.loads(blobs['judgments-v1.json'])
    require(spec['format'] == 'cco.judgment-ir.v1', 'unknown judgment IR')
    rules = spec['judgments']
    observations = inputs['evidence/observations.json']['observations']
    catalog = inputs['evidence/catalog.json']['sources']
    addendum = manifest.get('amendment')
    if addendum:
        edit = json.loads(blobs[addendum])
        require(edit['format'] == 'cco.judgment-amendment.v1', 'unknown judgment amendment')
        record = rules[edit['judgment']]
        obs = edit['observation'].copy()
        oid = obs.pop('id')
        require(oid not in observations and obs['source'] == record['case'] and
                edit['predicate']['observation'] == oid, 'invalid evidence amendment')
        observations[oid] = obs
        record['rule']['predicates'].append(edit['predicate'])
        record['rule']['description'] += ' ' + edit['rule_addendum']
        record['additional_observations'] = [oid]
        record['claim_addendum'] = edit['claim_addendum']
    validate_coordinates(catalog, observations)
    require(manifest['rule_sha256'] == content_digest(rules), 'edition IR digest mismatch')
    require(manifest['evidence_sha256'] == content_digest({'catalog': catalog,
                                                           'observations': observations}),
            'edition evidence digest mismatch')
    return inputs, originals, rules, observations, catalog


def _evaluate(predicates, selected, observations):
    """Evaluate the small closed predicate vocabulary against scoped transcriptions."""
    used = set()
    require(predicates, 'judgment rule requires premises')
    for test in predicates:
        op = test['op']
        key = test['observation']
        require(key in selected, f'unbound rule operand {key}')
        actual = observations[key]['value']
        used.add(key)
        if op == 'same_as':
            other = test['other']
            require(set(test) == {'op', 'observation', 'other'} and other in selected,
                    f'unbound comparison operand for {key}')
            used.add(other)
            passed = canonical(actual) == canonical(observations[other]['value'])
        else:
            require(set(test) == {'op', 'observation', 'value'}, f'bad {op} predicate')
            expected = test['value']
            if op == 'equals':
                passed = canonical(actual) == canonical(expected)
            elif op == 'gt':
                passed = type(actual) is int and type(expected) is int and actual > expected
            else:
                raise ValueError(f'unknown judgment predicate {op}')
        require(passed, f'judgment predicate {op} failed at {key}')
    require(used == set(selected), 'cited support differs from evaluated observations')


def _make_judgment(jid, spec, inputs, originals, observations, catalog, manifest):
    case = spec['case']
    path = 'fixtures/' + case + '.json'
    fixture = inputs[path]
    finding = fixture['finding']
    question = fixture['obligation']
    require(question['closure_sha256'] == manifest['closure_sha256'], 'fixture closure mismatch')
    require(set(spec['projections']) <= set(question['model_keys']), 'projection outside case scope')
    require(fixture['profile'] == inputs['contract/profile.json']['profile'], 'unsupported fixture')
    answer = pointer(fixture, spec['answer_pointer'])
    require(answer['scope'] == spec['scope'], 'historical answer scope mismatch')
    selected = answer['support'] + spec.get('additional_observations', [])
    require(len(selected) == len(set(selected)), 'duplicate judgment observation')
    rule = spec['rule']
    _evaluate(rule['predicates'], selected, observations)
    premise = answer.get('missing_premise')
    disposition = answer['disposition']
    require((disposition == 'HELD' and isinstance(premise, str) and premise.strip()) or
            (disposition == 'SUPPORTED' and premise is None), 'invalid disposition and premise')
    native = catalog[case]
    require(observations[case + '.revision']['value'] == native['revision'], 'source revision mismatch')
    schema = observations[case + '.schema']['value']
    require(schema == inputs['contract/profile.json']['producer_profiles'][case], 'unknown producer profile')
    source = {field: native[field] for field in ('archive', 'sha256', 'library_url', 'revision')}
    coordinates = []
    for oid in selected:
        obs = observations[oid]
        require(obs['source'] == case, 'cross-source observation')
        coordinates.append(dict(obs, id=oid, member_sha256=native['members'][obs['member']],
                                archive=native['archive'], archive_sha256=native['sha256'],
                                revision=native['revision'], library_url=native['library_url']))
    claim = answer['answer']
    if spec.get('claim_addendum'):
        claim += ' ' + spec['claim_addendum']
    require(finding['standing'] == 'INFORMATION_ONLY' and finding['authority_effect'] == 'NONE',
            'unexpected workbench standing')
    return {
        'id': jid, 'case': case, 'scope': spec['scope'], 'projections': spec['projections'],
        'subject': spec['subject'], 'operation': spec['operation'], 'property': spec['property'],
        'question': answer['question'], 'assumptions': question['assumptions'],
        'obligation': {'question': answer['question'], 'required_observations': selected,
                       'required_premise': premise},
        'observations': coordinates, 'claim': claim, 'disposition': disposition,
        'missing_premise': premise, 'standing': finding['standing'],
        'authority_effect': finding['authority_effect'], 'nonclaims': finding['nonclaims'],
        'rule': dict(rule, id=jid + '.rule', sha256=content_digest(rule)),
        'source': dict(source, id=case, schema=schema),
        'fixture': {'path': path, 'pointer': spec['answer_pointer'], 'sha256': digest(originals[path])},
    }


def load_edition(root, selector='r002'):
    """Load a named or digest-addressed edition using only its frozen constituents."""
    root = Path(root)
    manifest = _manifest(root, selector)
    inputs, originals, specs, observations, catalog = _load_inputs(root, manifest)
    judgments = {jid: _make_judgment(jid, spec, inputs, originals, observations, catalog, manifest)
                 for jid, spec in sorted(specs.items())}
    expected = {(case, '/finding/answers/' + str(i)) for case in catalog
                for i, _ in enumerate(inputs['fixtures/' + case + '.json']['finding']['answers'])}
    require({(j['case'], j['fixture']['pointer']) for j in judgments.values()} == expected and
            len(judgments) == len(expected), 'judgment IR does not cover the frozen answers exactly')
    return dict(manifest, digest=EDITION_ROOTS[manifest['id']], judgments=judgments)


def check_edition_sources(root, selector, original_directory):
    """Compare every transcription of the selected edition with exact original bytes."""
    root = Path(root)
    manifest = _manifest(root, selector)
    _, _, _, observations, catalog = _load_inputs(root, manifest)
    return check_sources(Path(original_directory), catalog, observations)
