"""Read the pinned Constitutional Computing Ontology and its judgment editions."""

import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from cco_editions import list_editions, load_edition
from verify import BASELINE_FILE, BASELINE_SHA, CLOSURE_MEMBER, INDEX_MEMBER, digest, read_json


ABI = 'cco.query.v1'
OPERATIONS = ('discover', 'inspect', 'project', 'explain')


def _validate_request(request):
    if not isinstance(request, dict) or request.get('abi') != ABI:
        raise ValueError(f'expected JSON request with abi {ABI}')
    op = request.get('op')
    if op not in OPERATIONS:
        raise ValueError(f'unknown query operation {op!r}')
    expected = {'abi', 'op', 'edition'}
    if op != 'discover':
        expected.add('target')
    if set(request) != expected:
        raise ValueError(f'{op} requires exactly the fields {sorted(expected)}')
    for name in expected:
        if not isinstance(request[name], str) or not request[name].strip():
            raise ValueError(f'{name} must be a nonempty string')


def _read_objects(root, edition):
    # Open the same bytes we hashed. Every envelope, source and index below
    # is inside the original GSM archive, identified independently of an edition.
    payload = (root / BASELINE_FILE).read_bytes()
    pin = read_json(root / 'baseline/pin.json')
    if (not isinstance(pin, dict) or digest(payload) != BASELINE_SHA or
            pin.get('sha256') != BASELINE_SHA or
            pin.get('file') != Path(BASELINE_FILE).name):
        raise ValueError('GSM archive pin mismatch')
    if any(pin.get(key) != value for key, value in edition['ontology'].items()):
        raise ValueError('GSM identity differs from the selected judgment edition')
    closure_digest = edition['closure_sha256']
    with ZipFile(BytesIO(payload)) as archive:
        closure = json.loads(archive.read(CLOSURE_MEMBER))
        archive_root = json.loads(archive.read('ARCHIVE_ROOT.json'))
        if (closure['closure_commitment_sha256'] != closure_digest or
                archive_root['closure_commitment_sha256'] != closure_digest or
                pin.get('closure_sha256') != closure_digest or
                pin.get('archive_root_sha256') != archive_root['archive_root_sha256']):
            raise ValueError('GSM closure does not match its pins and selected judgment edition')
        index = json.loads(archive.read(INDEX_MEMBER))
        if set(closure['members']) != {entry['address'] for entry in index.values()}:
            raise ValueError('GSM closure and object index disagree')
        return {key: json.loads(archive.read(index[key]['path'])) for key in sorted(index)}


def _object_summary(obj):
    return {'key': obj['local_key'], 'address': obj['address'], 'type': obj['object_type'],
            'title': obj['content']['title'], 'standing': obj['standing']}


def _judgment_summary(judgment):
    return {field: judgment[field] for field in ('id', 'case', 'scope', 'disposition', 'projections')}


def _resolve_object(objects, target):
    if target in objects:
        return objects[target]
    for obj in objects.values():
        if obj['address'] == target:
            return obj
    raise ValueError(f'unknown object key or exact address {target!r}')


def _discover(root, objects, judgments):
    projections = []
    for key, obj in objects.items():
        if obj['object_type'] == 'projection':
            row = _object_summary(obj)
            row['scope'] = obj['content']['data']['scope']
            row['judgment_count'] = sum(key in judgment['projections'] for judgment in judgments.values())
            projections.append(row)
    return {
        'editions': sorted(list_editions(root), key=lambda edition: edition['id']),
        'objects': [_object_summary(obj) for obj in objects.values()],
        'projections': projections,
        'judgments': [_judgment_summary(judgments[key]) for key in sorted(judgments)],
    }


def _project(objects, judgments, target):
    projection = _resolve_object(objects, target)
    if projection['object_type'] != 'projection':
        raise ValueError(f'{target!r} is not a projection')
    key = projection['local_key']
    related = []
    for obj in objects.values():
        links = obj['content']['links']
        relations = sorted(field for field, targets in links.items() if key in targets)
        if relations:
            related.append(dict(_object_summary(obj), relations=relations))
    return {
        'projection': projection,
        'objects': related,
        'judgments': [_judgment_summary(judgments[jid]) for jid in sorted(judgments)
                      if key in judgments[jid]['projections']],
    }


def query(root, request):
    """Return a JSON-compatible v1 reply. Request and lookup failures raise ValueError."""
    _validate_request(request)
    root = Path(root)
    edition = load_edition(root, request['edition'])
    objects = _read_objects(root, edition)
    judgments = edition['judgments']
    projection_keys = {key for key, obj in objects.items() if obj['object_type'] == 'projection'}
    for judgment in judgments.values():
        if not set(judgment['projections']).issubset(projection_keys):
            raise ValueError(f"unresolved judgment projection for {judgment['id']}")

    op = request['op']
    target = request.get('target')
    if op == 'discover':
        result = _discover(root, objects, judgments)
    elif op == 'inspect':
        if target in judgments:
            result = {'kind': 'judgment', 'judgment': judgments[target]}
        else:
            obj = _resolve_object(objects, target)
            sources = [objects[key] for key in obj['provenance']['source_refs']]
            result = {'kind': 'ontology_object', 'object': obj, 'sources': sources}
    elif op == 'project':
        result = _project(objects, judgments, target)
    else:
        if target not in judgments:
            raise ValueError(f'unknown judgment ID {target!r}')
        judgment = judgments[target]
        result = {'judgment': judgment, 'projection_objects': [
            _object_summary(objects[key]) for key in sorted(judgment['projections'])
        ]}
    return {'abi': ABI, 'op': op, 'edition': edition['id'], 'edition_digest': edition['digest'],
            'closure_sha256': edition['closure_sha256'], 'result': result}
