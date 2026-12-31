"""Read-only, exact-edition receiver for Constitutional Compiler evidence archives."""

import json
import re
import zlib
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from cco_editions import EDITION_ROOTS, _load_inputs, _make_judgment, _manifest
from verify import baseline, canonical, digest, pointer, require


ABI = 'cco.receiver.v1'
CATALOG_SHA256 = '2c23a451a94e7e4a0fd02ede7f4f09f59857a29f88db3d52f5139de5e7204788'
_HEX = re.compile(r'[0-9a-f]{40}')
_HANDOFF_REVISION = re.compile(r'(?:Source commit:|Source Git revision)\s*`([0-9a-f]{40})`')


def _adapters(root):
    raw = (Path(root) / 'receiver/adapters.json').read_bytes()
    require(digest(raw) == CATALOG_SHA256, 'receiver adapter catalog digest mismatch')
    return json.loads(raw)['adapters']


def adapter_catalog(root):
    return {'abi': ABI, 'op': 'receiver-profiles', 'standing': 'INFORMATION_ONLY',
            'authority_effect': 'NONE', 'catalog_sha256': CATALOG_SHA256,
            'adapters': _adapters(root)}


class _Members:
    """Select records in the same archive bytes that furnished the packet digest."""

    def __init__(self, archive):
        self.archive = archive
        self.entries = {}
        for entry in archive.infolist():
            require(entry.filename not in self.entries, 'duplicate native member name')
            self.entries[entry.filename] = entry
        self.json_documents = {}
        self.text_lines = {}
        self.member_digests = {}

    def read(self, name):
        require(name in self.entries, f'missing native member {name}')
        raw = self.archive.read(self.entries[name])
        self.member_digests[name] = digest(raw)
        return raw

    def document(self, name):
        if name not in self.json_documents:
            self.json_documents[name] = json.loads(self.read(name))
        return self.json_documents[name]

    def lines(self, name):
        if name not in self.text_lines:
            self.text_lines[name] = self.read(name).decode('utf-8').splitlines()
        return self.text_lines[name]


def _identify(members):
    """Read native identity hints for mismatch/hold classification, never admission."""
    identities = set()
    for name, entry in members.entries.items():
        if name.rsplit('/', 1)[-1] != 'summary.json':
            continue
        # Only small native identity headers are read before authentication.
        if entry.file_size > 65536:
            continue
        directory = name[:-len('summary.json')]
        paths = [(directory + 'git-lineage.json', '/new_commit'),
                 (directory + 'REVIEW-HANDOFF.md', None)]
        if directory.endswith('replay/'):
            paths.append((directory[:-len('replay/')] + 'lineage.json', '/commit'))
        candidates = [(member, field) for member, field in paths if member in members.entries]
        if not candidates:
            continue
        document = members.document(name)
        schema = document.get('schema') if isinstance(document, dict) else None
        if not isinstance(schema, str) or not schema:
            continue
        for member, field in candidates:
            if members.entries[member].file_size > 65536:
                continue
            if field:
                metadata = members.document(member)
                revision = metadata.get(field[1:]) if isinstance(metadata, dict) else None
            else:
                match = _HANDOFF_REVISION.search('\n'.join(members.lines(member)))
                revision = match.group(1) if match else None
            if isinstance(revision, str) and _HEX.fullmatch(revision):
                identities.add((schema, revision))
    require(len(identities) == 1, 'packet has no unambiguous native schema and source revision')
    return identities.pop()


def _packet(row):
    return {**{k: row[k] for k in ('archive', 'sha256', 'schema', 'revision', 'source')},
            'adapter': row['id']}


def _extract(members, row, source, observations):
    """Recover each scoped value from the native member before evaluating its rule."""
    extracted = {}
    for oid, spec in sorted(observations.items()):
        if spec['source'] != row['source']:
            continue
        name = spec['member']
        if 'pointer' in spec:
            value = pointer(members.document(name), spec['pointer'])
        else:
            lines = members.lines(name)
            index, start = spec['line'] - 1, spec['start']
            require(0 <= index < len(lines), f'{oid}: missing source line')
            value = lines[index][start:start + len(spec['value'])]
        require(members.member_digests[name] == source['members'][name], f'{oid}: native member digest mismatch')
        require(canonical(value) == canonical(spec['value']), f'{oid}: edition observation differs from source')
        extracted[oid] = dict(spec, value=value)
    return extracted


def _resolved_observations(extracted, source):
    return {oid: dict(spec, id=oid, archive=source['archive'], archive_sha256=source['sha256'],
                      revision=source['revision'], member_sha256=source['members'][spec['member']],
                      library_url=source['library_url']) for oid, spec in extracted.items()}


def _roots(members, spec):
    name = spec['member']
    document = members.document(name)
    require(members.member_digests[name] == spec['member_sha256'], 'identity member digest mismatch')
    roots = {}
    for role, path in spec['pointers'].items():
        value = pointer(document, path)
        require(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value), f'invalid native {role}')
        roots[role] = {'member': name, 'pointer': path, 'member_sha256': spec['member_sha256'], 'value': value}
    return roots


def _native_cases(row, members, observations, judgments):
    record = row['record']
    identity = observations[record['identity_observation']]
    native = pointer(members.document(identity['member']), record['pointer'])
    require(digest(canonical(native).encode('utf-8')) == record['record_sha256'], 'native record digest mismatch')
    if record['scope'] == 'CASE':
        require(identity['pointer'] == record['pointer'] + '/id' and
                identity['value'] == record['id'] == native['id'], 'wrong native case identity')
    else:
        require(identity['pointer'] == record['pointer'] == '/' + record['id'] and
                canonical(native) == canonical(identity['value']), 'wrong native ledger field identity')
    ids = record['judgment_ids']
    require(all(jid in judgments and judgments[jid]['scope'] == record['scope'] for jid in ids),
            'native case binding references an inapplicable judgment')
    observation_ids = sorted({obs['id'] for jid in ids for obs in judgments[jid]['observations']})
    return {record['id']: {'id': record['id'], 'member': identity['member'], 'pointer': record['pointer'],
                           'member_sha256': identity['member_sha256'], 'record_sha256': record['record_sha256'],
                           'observation_ids': observation_ids, 'judgment_ids': ids}}


def _bind(root, row, members, manifest):
    inputs, originals, rules, observations, catalog = _load_inputs(root, manifest)
    key = row['source']
    source = catalog[key]
    require(all(source[k] == row[k] for k in ('archive', 'sha256', 'revision', 'library_url')),
            'adapter and judgment edition source bindings differ')
    extracted = _extract(members, row, source, observations)
    require(extracted[key + '.schema']['value'] == row['schema'] and
            extracted[key + '.revision']['value'] == row['revision'], 'native schema or revision mismatch')
    findings = {jid: _make_judgment(jid, spec, inputs, originals, extracted, catalog, manifest)
                for jid, spec in sorted(rules.items()) if spec['case'] == key}
    handoff = row['reproduction']['handoff']
    lines = members.lines(handoff['member'])
    require(members.member_digests[handoff['member']] == handoff['member_sha256'] and
            all(1 <= number <= len(lines) for number in handoff['lines']), 'source reproduction binding mismatch')
    resolved = _resolved_observations(extracted, source)
    return {'status': 'INGESTED', 'packet': _packet(row), 'observations': resolved,
            'judgments': findings, 'identity_roots': _roots(members, row['roots']),
            'native_cases': _native_cases(row, members, resolved, findings),
            'reproduction': row['reproduction'], 'missing_premise': None}


def _unavailable(envelope, status, packet, reason):
    return dict(envelope, status=status, packet=packet, observations={}, judgments={}, identity_roots={},
                native_cases={}, reproduction={}, missing_premise=reason)


def ingest(root, packet_path, edition='r002'):
    root, path = Path(root), Path(packet_path)
    manifest = _manifest(root, edition)
    closure, _ = baseline(root)
    require(closure == manifest['closure_sha256'], 'receiver and judgment ontology closures differ')
    envelope = {'abi': ABI, 'op': 'ingest', 'edition': manifest['id'],
                'edition_digest': EDITION_ROOTS[manifest['id']], 'closure_sha256': closure,
                'adapter_catalog_sha256': CATALOG_SHA256, 'standing': 'INFORMATION_ONLY',
                'authority_effect': 'NONE', 'method': 'ARCHIVED_RECORD_INSPECTION', 'reexecuted_compiler_cases': 0}
    registry = _adapters(root)
    try:
        raw = path.read_bytes()
    except OSError:
        return _unavailable(envelope, 'SOURCE_UNAVAILABLE', {'archive': path.name, 'sha256': None},
                            'A readable copy of the original compiler evidence packet.')
    checksum = digest(raw)
    authenticated = next((row for row in registry if row['sha256'] == checksum), None)
    by_name = next((row for row in registry if row['archive'] == path.name), None)
    packet = {'archive': path.name, 'sha256': checksum}
    if authenticated is not None:
        # These exact archive bytes are registered. A failed local adapter, edition
        # or ontology check is a workbench error, never a producer integrity finding.
        with ZipFile(BytesIO(raw)) as archive:
            members = _Members(archive)
            packet = _packet(authenticated)
            if authenticated['support'] == 'SUPPORTED':
                return dict(envelope, **_bind(root, authenticated, members, manifest))
            schema, revision = _identify(members)
            require((schema, revision) == (authenticated['schema'], authenticated['revision']),
                    'registered unsupported packet disagrees with its local identity record')
            result = _unavailable(envelope, 'HELD_UNSUPPORTED_REVISION', packet,
                                  'A reviewed interpretation adapter for this exact native schema and source revision.')
            result['reproduction'] = authenticated['reproduction']
            return result

    try:
        with ZipFile(BytesIO(raw)) as archive:
            members = _Members(archive)
            if by_name is not None:
                packet['expected_sha256'] = by_name['sha256']
                raise ValueError('canonical packet name has different bytes from its registered archive')
            schema, revision = _identify(members)
            packet.update(schema=schema, revision=revision)
            registered = next((row for row in registry if row['revision'] == revision), None)
            if registered is not None:
                packet['expected_sha256'] = registered['sha256']
                raise ValueError('archive claiming a registered native revision has a different archive digest')
            return _unavailable(envelope, 'HELD_UNSUPPORTED_REVISION', packet,
                                'A reviewed interpretation adapter and archive binding for this native schema and source revision.')
    except (BadZipFile, ValueError, KeyError, IndexError, OSError, EOFError, RuntimeError, zlib.error) as exc:
        return _unavailable(envelope, 'REJECTED_SOURCE_INTEGRITY', packet,
                            f'A source packet matching the registered binding. Verification detail: {exc}')
