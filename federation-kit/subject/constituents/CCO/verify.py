"""Replay the three Turn A interpretation fixtures. Python 3.9+, standard library."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, BadZipFile


ROOT = Path(__file__).resolve().parent
SOURCES = ('T2', 'T4', 'T6')
BASELINE_SHA = '12644237da9330dbbe9841d67d2106ea1efe3b6f9468f02baed24123fcdda938'
BASELINE_FILE = 'baseline/CCO_Governed_Semantic_Model_r001.zip'
CLOSURE_MEMBER = 'closures/CCO_TOPIC_CLOSURE_R001.json'
INDEX_MEMBER = 'indexes/CURRENT_OBJECT_INDEX.json'


class Invalid(ValueError):
    """Input or pinned expectation is inconsistent with the Turn A profile."""


class MissingOriginal(Invalid):
    """The explicitly requested comparison cannot start without the source file."""


class SourceMismatch(Invalid):
    """The supplied original differs from the exact pinned packet."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


def digest(data):
    return sha256(data).hexdigest()


def canonical(value):
    # Type-preserving comparison for JSON. Python treats True as equal to 1.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def pointer(document, address):
    """Resolve an RFC 6901 JSON pointer. Only addressable array elements are accepted."""
    if address == '':
        return document
    require(isinstance(address, str) and address.startswith('/'), f'invalid JSON pointer {address!r}')
    for token in address[1:].split('/'):
        require(re.search(r'~(?![01])', token) is None, f'invalid escape in {address!r}')
        token = token.replace('~1', '/').replace('~0', '~')
        if isinstance(document, dict):
            require(token in document, f'object key missing at {address!r}')
            document = document[token]
        elif isinstance(document, list):
            require(re.fullmatch(r'0|[1-9][0-9]*', token), f'invalid array index at {address!r}')
            index = int(token)
            require(index < len(document), f'index out of range at {address!r}')
            document = document[index]
        else:
            raise Invalid(f'cannot traverse scalar at {address!r}')
    return document


SCHEMA_TYPES = {'object': dict, 'array': list, 'string': str, 'integer': int, 'boolean': bool}
SCHEMA_META = {'$schema', '$id', '$comment', 'title', 'description'}
SCHEMA_CHECKS = {'type', 'properties', 'required', 'additionalProperties', 'enum', 'const',
                 'items', 'minItems', 'uniqueItems', 'minLength'}


def validate_shape(value, schema, where):
    """Interpret only the closed schema vocabulary used by this edition."""
    unexpected = set(schema) - SCHEMA_CHECKS - SCHEMA_META
    require(not unexpected, f'{where}: unsupported schema keywords {sorted(unexpected)}')
    kind = schema.get('type')
    if kind is not None:
        require(kind in SCHEMA_TYPES, f'{where}: unsupported schema type {kind}')
        require(type(value) is SCHEMA_TYPES[kind], f'{where}: expected {kind}')
    if 'const' in schema:
        require(canonical(value) == canonical(schema['const']), f'{where}: unexpected constant')
    if 'enum' in schema:
        require(any(canonical(value) == canonical(v) for v in schema['enum']), f'{where}: invalid enum value')
    if isinstance(value, dict):
        props = schema.get('properties', {})
        missing = set(schema.get('required', [])) - value.keys()
        require(not missing, f'{where}: missing fields {sorted(missing)}')
        if schema.get('additionalProperties') is False:
            extra = set(value) - props.keys()
            require(not extra, f'{where}: unexpected fields {sorted(extra)}')
        for key in sorted(props.keys() & value.keys()):
            validate_shape(value[key], props[key], f'{where}.{key}')
    if isinstance(value, list):
        require(len(value) >= schema.get('minItems', 0), f'{where}: too few items')
        if schema.get('uniqueItems'):
            require(len({canonical(v) for v in value}) == len(value), f'{where}: duplicate items')
        if 'items' in schema:
            for index, item in enumerate(value):
                validate_shape(item, schema['items'], f'{where}[{index}]')
    if isinstance(value, str):
        require(len(value) >= schema.get('minLength', 0), f'{where}: string too short')


def baseline(root):
    path = root / BASELINE_FILE
    require(digest(path.read_bytes()) == BASELINE_SHA, 'GSM baseline ZIP digest mismatch')
    with ZipFile(path) as archive:
        closure = json.loads(archive.read(CLOSURE_MEMBER))
        entries = json.loads(archive.read(INDEX_MEMBER))
    members = set(closure['members'])
    require(members == {v['address'] for v in entries.values()}, 'GSM index disagrees with closure')
    return closure['closure_commitment_sha256'], set(entries)


def checked_inputs(root):
    pins = read_json(root / 'tests' / 'fixture_digests.json')
    required = {'contract/exchange.schema.json', 'contract/profile.json', 'evidence/catalog.json', 'evidence/observations.json'}
    required.update(f'fixtures/{source}.json' for source in SOURCES)
    require(set(pins) == required, 'incomplete fixture digest register')
    for path, expected in sorted(pins.items()):
        require(digest((root / path).read_bytes()) == expected, f'fixture digest mismatch: {path}')
    return len(pins)


def validate_coordinates(catalog, observations):
    require(set(catalog) == set(SOURCES), 'unexpected compiler packet roster')
    for name, source in catalog.items():
        filename = source['archive']
        require(Path(filename).name == filename, f'{name}: invalid source basename')
        require(re.fullmatch('[0-9a-f]{64}', source['sha256']), f'{name}: source digest')
        require(re.fullmatch('[0-9a-f]{40}', source['revision']), f'{name}: source revision')
        for member, hash_value in source['members'].items():
            require(re.fullmatch('[0-9a-f]{64}', hash_value), f'{name}: bad digest for {member}')
    for key, obs in observations.items():
        source = obs['source']
        require(source in catalog and key.startswith(source + '.'), f'{key}: source is not bound')
        require(obs['member'] in catalog[source]['members'], f'{key}: missing member binding')
        require('value' in obs, f'{key}: no expected observed value')
        if 'pointer' in obs:
            require('line' not in obs and 'start' not in obs, f'{key}: ambiguous locator')
            require(isinstance(obs['pointer'], str) and (obs['pointer'] == '' or obs['pointer'].startswith('/')), f'{key}: invalid pointer')
        else:
            require(type(obs['line']) is int and obs['line'] >= 1, f'{key}: invalid text line')
            require(type(obs['start']) is int and obs['start'] >= 0, f'{key}: invalid text offset')
            require(isinstance(obs['value'], str) and obs['value'], f'{key}: text selector requires text')


def check_sources(directory, catalog, observations, source_ids=SOURCES):
    matched = 0
    for source_id in source_ids:
        source = catalog[source_id]
        path = directory / source['archive']
        if not path.is_file():
            raise MissingOriginal(f'missing {source_id} archive: {source["archive"]}')
        if digest(path.read_bytes()) != source['sha256']:
            raise SourceMismatch(f'{source_id}: original archive digest mismatch')
        with ZipFile(path) as archive:
            names = archive.namelist()
            for member, hash_value in sorted(source['members'].items()):
                require(names.count(member) == 1, f'{source_id}: missing or duplicate member {member}')
                raw = archive.read(member)
                require(digest(raw) == hash_value, f'{source_id}: member digest mismatch at {member}')
                relevant = [(k, o) for k, o in observations.items() if o['source'] == source_id and o['member'] == member]
                document = json.loads(raw) if any('pointer' in o for _, o in relevant) else None
                lines = raw.decode('utf-8').splitlines() if any('line' in o for _, o in relevant) else []
                for key, obs in relevant:
                    if 'pointer' in obs:
                        actual = pointer(document, obs['pointer'])
                    else:
                        line = obs['line'] - 1
                        require(line < len(lines), f'{key}: source line missing')
                        start = obs['start']
                        actual = lines[line][start:start + len(obs['value'])]
                    require(canonical(actual) == canonical(obs['value']), f'{key}: observed value differs from original')
                    matched += 1
    require(matched == len(observations), 'unverified evidence coordinates')
    return matched


# Native predicates chosen from the original packets. Fixture answers are hand-labeled.
NATIVE_EXPECTATIONS = {
    'T2': {
        'join': 'HELD_DISTINCT_ID_NAMESPACE_NO_JOIN_CONTRACT', 'consumed': 41,
        'permit_count': 23, 'commitment_count': 508, 'matched_launch': 0,
        'status': 'PASS_RECORDED_CANDIDATE_SHADOW', 'schema': 'mcct.maturity2.shadow.v1',
    },
    'T4': {
        'case_id': 'aggregate_input_boundary', 'input_bytes': 621214, 'case_match': True,
        'expected': {'reason': 'INPUT_LIMIT', 'status': 'INPUT_REFUSED'},
        'status': 'PASS_BOUNDED', 'schema': 'mcct.bootstrap4.object-link.qualification.v1',
    },
    'T6': {
        'case_id': 'control/rewrite-policy', 'case_match': True,
        'expected': {'reason': 'REQUIRE', 'status': 'REFUSED'},
        'cases': 1237, 'matched': 1237, 'ugk_occurrences': 0, 'live_effect_grants': 0,
        'donor_cgre_occurrences': 55, 'native_observations': 4948,
        'target_native_executions': 0, 'independent_acceptance': 'independent acceptance HELD',
        'admission': 'NOT_ESTABLISHED', 'authority_effect': 'NONE',
        'status': 'PASS_BOUNDED', 'schema': 'mcct.maturity6r2.summary.v1',
    },
}


def native_predicates(source, observations):
    values = {k.split('.', 1)[1]: obs['value'] for k, obs in observations.items() if obs['source'] == source}
    expected = dict(NATIVE_EXPECTATIONS[source], standing='INFORMATION_ONLY', authority_effect='NONE', live_effect_grants=0, g0='CLOSED')
    for field, expected_value in expected.items():
        require(field in values and canonical(values[field]) == canonical(expected_value), f'{source}.{field}: native expectation failed')
    if source == 'T4':
        require('524,288' in values['ceiling_text'] and values['input_bytes'] > 524288, 'T4: input boundary differs')
    lanes = {'T2': (), 'T4': ('clang', 'direct_elf', 'gcc'), 'T6': ('clang', 'direct', 'gcc', 'reconstructed')}
    for lane in lanes[source]:
        require(values['lane_' + lane] == values['expected'], f'{source}: {lane} disagrees with expected outcome')


# Each predicate binds an editorial judgment to the source values that warrant it.
EXPECTED_CLAIMS = {
    'T2': [('LEDGER', 'SUPPORTED', ('permit_count', 'consumed', 'commitment_count')),
           ('LEDGER', 'HELD', ('join', 'held_explanation'))],
    'T4': [('CASE', 'SUPPORTED', ('input_bytes', 'ceiling_text', 'lane_clang')),
           ('CASE', 'SUPPORTED', ('expected', 'case_match', 'lane_gcc')),
           ('CASE', 'HELD', ('input_bytes', 'ceiling_text'))],
    'T6': [('CAMPAIGN', 'SUPPORTED', ('cases', 'matched', 'native_observations')),
           ('CASE', 'SUPPORTED', ('case_id', 'expected', 'case_match')),
           ('CAMPAIGN', 'HELD', ('ugk_occurrences', 'target_native_executions')),
           ('CAMPAIGN', 'HELD', ('admission', 'independent_acceptance'))],
}


def check_fixture(fixture, source, schema, closure, model_keys, catalog, observations):
    validate_shape(fixture, schema, source)
    require(fixture['id'] == source and fixture['source'] == source, f'{source}: filing identity mismatch')
    obligation = fixture['obligation']
    require(obligation['closure_sha256'] == closure, f'{source}: wrong ontology closure')
    require(set(obligation['model_keys']) <= model_keys, f'{source}: unknown model key')
    evidence = fixture['evidence']
    ids = set(evidence['observation_ids'])
    require(ids == {k for k, o in observations.items() if o['source'] == source}, f'{source}: evidence roster differs from source coordinates')
    require(observations[source + '.revision']['value'] == catalog[source]['revision'], f'{source}: revision mismatch')
    roles = evidence.get('identity_roles', {})
    expected_roles = {'subject_root', 'correspondence_root', 'occurrence_root'} if source == 'T6' else set()
    require(set(roles) == expected_roles, f'{source}: unrecognized identity role mapping')
    for role, key in roles.items():
        require(key in ids, f'{source}: identity outside cited observations')
        obs = observations[key]
        require(obs['member'] == 'identity.json' and obs.get('pointer') == '/' + role and re.fullmatch('[a-f0-9]{64}', obs['value']), f'{source}: {role} incorrect identity binding')
    finding = fixture['finding']
    require(finding['standing'] == observations[source + '.standing']['value'], f'{source}: standing mismatch')
    require(finding['authority_effect'] == observations[source + '.authority_effect']['value'], f'{source}: authority mismatch')
    for item in finding['answers']:
        require(set(item['support']) <= ids, f'{source}: claim cites observations outside its evidence')
        if item['disposition'] == 'HELD':
            require(item.get('missing_premise', '').strip(), f'{source}: missing premise for held claim')
    for scope, disposition, support_ids in EXPECTED_CLAIMS[source]:
        required = {source + '.' + key for key in support_ids}
        matches = [a for a in finding['answers'] if a['scope'] == scope
                   and a['disposition'] == disposition and required <= set(a['support'])]
        require(len(matches) == 1, f'{source}: required {scope} {disposition} finding missing or ambiguous for {support_ids}')
    native_predicates(source, observations)
    return {'source_revision': catalog[source]['revision'], 'observation_count': len(ids),
            'fixture': f'fixtures/{source}.json', 'answers': finding['answers']}


def run(root, source_dir=None):
    pinned = checked_inputs(root)
    closure, model_keys = baseline(root)
    schema = read_json(root / 'contract' / 'exchange.schema.json')
    catalog = read_json(root / 'evidence' / 'catalog.json')['sources']
    observations = read_json(root / 'evidence' / 'observations.json')['observations']
    validate_coordinates(catalog, observations)
    profile = read_json(root / 'contract' / 'profile.json')
    require(profile['profile'] == schema['properties']['profile']['const'], 'exchange schema and profile disagree')
    require(set(profile['producer_profiles']) == set(SOURCES), 'unrecognized producer profile roster')
    fixtures = {}
    for source in SOURCES:
        require(profile['producer_profiles'][source] == observations[source + '.schema']['value'], f'{source}: unsupported producer schema')
        filing = read_json(root / 'fixtures' / (source + '.json'))
        fixtures[source] = check_fixture(filing, source, schema, closure, model_keys, catalog, observations)
    original = {'status': 'NOT_RUN', 'archives_checked': 0, 'members_checked': 0, 'coordinates_matched': 0}
    if source_dir is not None:
        matched = check_sources(source_dir, catalog, observations)
        original = {'status': 'PASS', 'archives_checked': len(catalog), 'coordinates_matched': matched,
                    'members_checked': sum(len(s['members']) for s in catalog.values())}
    return {'profile': 'cco.turn-a.verification.v1', 'status': 'PASS', 'standing': 'INFORMATION_ONLY',
            'authority_effect': 'NONE', 'scope': 'Pinned archive identity, exchange fixtures and recorded interpretations',
            'reexecuted_compiler_cases': 0, 'pinned_exchange_files': pinned, 'baseline_sha256': BASELINE_SHA,
            'ontology_closure_sha256': closure, 'fixtures': fixtures, 'original_source_comparison': original}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, metavar='DIR', help='Compare against all three original evidence ZIPs in DIR.')
    args = parser.parse_args()
    try:
        report = run(ROOT, args.sources)
    except (MissingOriginal, SourceMismatch) as exc:
        reason = 'ORIGINAL_COMPARISON_UNAVAILABLE' if isinstance(exc, MissingOriginal) else 'REJECT_SOURCE_BINDING'
        print(json.dumps({'status': 'FAIL', 'reason': reason, 'error': str(exc), 'authority_effect': 'NONE'}, sort_keys=True))
        return 1
    except (ValueError, OSError, KeyError, IndexError, TypeError, BadZipFile) as exc:
        print(json.dumps({'status': 'FAIL', 'error': str(exc), 'authority_effect': 'NONE'}, sort_keys=True))
        return 1
    print(json.dumps(report, sort_keys=True, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
