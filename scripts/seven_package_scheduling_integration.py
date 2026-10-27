"""Additive editorial navigation for fixed PR131 + PR134; no authority writes."""
from pathlib import Path
import argparse
import copy
import hashlib
import json

import seven_package_companion_integration as prior
from content_integrity import Checker, markdown_links, pointer
from content_schema_validation import dependencies, reject_external_refs, deny_retrieval

DIRECTORY = Path('content/integrations/seven-package-scheduling-20261027')
SCHED = 'content/drafts/info-process-industrial-engineer/scheduling-basics/learning-supplement.json'
CONTEXT = str(Path(SCHED).parent / 'concept-connections.json')
REVIEW = str(Path(SCHED).parent / 'source-review.json')
HEADS = {'pr131': '63ecedbfc3f2c35533f157feeb0a8e173929052f',
         'pr134': 'f5d920a288fbc645a71acda7daa27aed4d4387cc'}
MANIFEST_SHA256 = 'ba111e252eb1c1e9376fc413e264bb34dfe76abfb45b275c093d8a6eb600b8ba'
read, require, local = prior.read, prior.require, prior.local


def check_schedule(package):
    nodes = {e['id']: e for e in package['entities']}
    require(len(nodes) == len(package['entities']) == 38, 'SCHEDULING_DUPLICATE_ID')
    ranges = {'targetsObjective': 'objective', 'usesConcept': 'concept',
              'usesEvidence': 'scenario-evidence', 'hasExplanation': 'explanation',
              'citesPrimarySource': 'reference'}
    domains = {'targetsObjective': {'block', 'question', 'flashcard', 'practice'},
               'usesConcept': {'block', 'question', 'flashcard', 'practice'},
               'usesEvidence': {'block', 'question', 'practice'},
               'hasExplanation': {'question'}, 'citesPrimarySource': {'block'}}
    edges = set()
    for e in package['relations']:
        s, p, t = e['source'], e['predicate'], e['target']
        require(s in nodes and t in nodes and s != t, 'DANGLING_SCHEDULING_RELATION')
        require((s, p, t) not in edges, 'DUPLICATE_SCHEDULING_RELATION')
        require(e['state'] == 'PROPOSED' and e['canonicalRelationId'] is None
                and e['officialMapping'] is False, 'RELATION_PROMOTION')
        if p == 'contains':
            require(nodes[s]['kind'] == 'lesson' and nodes[t]['kind'] != 'lesson', 'RELATION_DIRECTION')
        else:
            require(p in ranges and nodes[s]['kind'] in domains[p]
                    and nodes[t]['kind'] == ranges[p], 'RELATION_DIRECTION')
        edges.add((s, p, t))
    require(len(edges) == 125, 'SCHEDULING_RELATION_COUNT')
    return nodes


def model(root):
    root = Path(root).resolve()
    old = prior.model(root)
    package, context, review = [read(root, p) for p in [SCHED, CONTEXT, REVIEW]]
    for d in [package, context, review]:
        prior.prior.held(d)
        require(d['expertApproval'] == 'HOLD', 'EXPERT_PROMOTION')
    require(package['programme'] == read(root, prior.OS)['programme'], 'PROGRAMME_RECLASSIFIED')
    nodes = check_schedule(package)
    registry = set()
    for row in old['packages']:
        registry.update(n['id'] for n in read(root, row['path'])['entities'])
    for path in [prior.prior.SELECT, prior.OS]:
        registry.update(n['id'] for n in read(root, path)['entities'])
    registry.update(read(root, prior.prior.JOIN)['preservedEditorialIds'])
    require(len(registry) == 346 and not registry.intersection(nodes), 'COMBINED_ID_COLLISION')
    paths = prior.prior.objective_paths(package)
    expected_kinds = ['DIFFERENT_DOMAIN_CONTEXT', 'DIFFERENT_DOMAIN_CONTEXT',
                      'DIFFERENT_MEASUREMENT_CONTEXT', 'SHARED_EVIDENCE_PRACTICE_CANDIDATE']
    require(len(context['connections']) == len(review['selectedValues']) == 4, 'CONTEXT_COUNT')
    refs = []
    for i, c in enumerate(context['connections']):
        target = review['selectedValues'][i]
        value = pointer(review, c['targetSnapshotPointer'])
        actual = pointer(read(root, target['sourcePath']), target['sourcePointer'])
        require(c['source'] in nodes and nodes[c['source']]['kind'] == 'concept'
                and c['target'] == target['entityId'] and value == actual == target['value'],
                'CONTEXT_DIRECTION_OR_TARGET')
        require(c['targetValueSha256'] == target['valueSha256'] ==
                hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                    separators=(',', ':')).encode()).hexdigest(), 'CONTEXT_SNAPSHOT_CHANGED')
        require(c['predicate'] == 'relatedEditorialContext' and c['candidateKind'] == expected_kinds[i]
                and c['state'] == 'PROPOSED' and c['canonicalRelationId'] is None
                and c['officialMapping'] is False, 'CONTEXT_IDENTITY_OR_APPROVAL')
        refs.append({'sourcePath': CONTEXT, 'sourcePointer': '/connections/' + str(i),
                     'targetSourcePath': target['sourcePath'],
                     'targetSourcePointer': target['sourcePointer'],
                     'targetKind': 'objective' if i in [1, 2] else 'concept', **copy.deepcopy(c)})
    return {'format': 'securitylearning.seven-package-scheduling-integration', 'formatRevision': 1,
        'schemaStatus': 'PROPOSED_EDITORIAL_NAVIGATION_NOT_RUNTIME_DTO', 'sourceHeads': HEADS,
        'counts': {**old['counts'], 'schedulingSupplementEntities': 38,
            'schedulingInternalRelations': 125, 'schedulingObjectivePaths': 4,
            'schedulingContextCandidateReferences': 4, 'scopedUniqueEditorialIds': 384},
        'countingBoundary': '7 independent packages / 250 entities / 816 internal relations / 26 paths remain unchanged. Scheduling is a companion, never an eighth package. Scoped IDs: 346+38=384; not repository totals or approved concepts.',
        'packages': copy.deepcopy(old['packages']),
        'packageObjectivePaths': copy.deepcopy(old['packageObjectivePaths']),
        'selectObjectivePaths': copy.deepcopy(old['selectObjectivePaths']),
        'osObjectivePaths': copy.deepcopy(old['osObjectivePaths']),
        'schedulingObjectivePaths': paths,
        'sqlSequence': copy.deepcopy(old['sqlSequence']), 'workbook': copy.deepcopy(old['workbook']),
        'knownReuse': copy.deepcopy(old['knownReuse']),
        'sqlBoundaryCandidateRefs': copy.deepcopy(old['sqlBoundaryCandidateRefs']),
        'osContextCandidateRefs': copy.deepcopy(old['osContextCandidateRefs']),
        'schedulingContextCandidateRefs': refs,
        'osReadingSequence': {'programmeId': prior.prior.PROGRAMME,
            'bindingKind': 'EDITORIAL_AUDIENCE_ONLY',
            'status': 'EDITORIAL_READING_ORDER_NOT_CANONICAL_PREREQUISITE',
            'steps': [str(Path(prior.OS).parent / 'lesson.ko.md'), str(Path(SCHED).parent / 'lesson.ko.md')],
            'canonicalRelationId': None, 'officialMapping': False},
        'preservedHolds': {**copy.deepcopy(old['preservedHolds']),
            'actualKernelScheduling': 'NOT_RUN', 'actualCpuOrLatencyMeasurement': 'NOT_RUN'},
        'canonicalWrites': 0, 'learnerEvidenceWrites': 0, 'officialMappings': [],
        'reviewer': None, 'decision': None, 'semanticEquivalenceApproved': False,
        'canonicalApproval': 'HOLD', 'expertApproval': 'HOLD', 'officialMappingApproval': 'HOLD',
        'rightsStatus': 'UNKNOWN', 'rightsApproval': 'HOLD',
        'publicationDecision': 'HOLD', 'publishable': False}


def validate(root):
    root = Path(root).resolve()
    raw = local(root, DIRECTORY / 'inputs.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256, 'MANIFEST_CHANGED')
    pins = read(root, DIRECTORY / 'inputs.json')
    require(pins['sourceHeads'] == HEADS and len(pins['files']) == 1230
            and len({r['path'] for r in pins['files']}) == 1230, 'MANIFEST_COVERAGE')
    for row in pins['files']:
        b = local(root, row['path']).read_bytes()
        require(prior.prior.blob(b) == row['gitBlobSha'] and prior.prior.digest(b) == row['sha256'],
                'PRESERVED_INPUT_CHANGED:' + row['path'])
    actual, expected = read(root, DIRECTORY / 'index.json'), model(root)
    require(actual == expected, 'INTEGRATION_INDEX_DRIFT')
    schema = read(root, DIRECTORY / 'integration.schema.json')
    versions = dependencies()
    from jsonschema import Draft202012Validator
    from referencing import Registry
    reject_external_refs(schema)
    Draft202012Validator.check_schema(schema)
    require(not list(Draft202012Validator(schema, registry=Registry(retrieve=deny_retrieval)).iter_errors(actual)),
            'INTEGRATION_SCHEMA_INVALID')
    page = local(root, DIRECTORY / 'README.ko.md')
    checker = Checker(root)
    for ref in markdown_links(page.read_text()):
        checker.local(page.parent, ref, page, 'scheduling-integration')
    require(not checker.errors, 'BROKEN_READER_LINK')
    return {'status': 'PASS', 'scope': 'FIXED_INPUT_PRESERVATION_AND_EDITORIAL_NAVIGATION_ONLY',
        'sourceHeads': HEADS, 'preservedFiles': 1230, 'counts': actual['counts'],
        'schemaDocuments': 1, 'dependencies': versions, 'canonicalApproval': 'HOLD',
        'officialMappingApproval': 'HOLD', 'rightsApproval': 'HOLD', 'publicationDecision': 'HOLD',
        'rdf': 'NOT_RUN', 'shacl': 'NOT_RUN', 'actualKernelScheduling': 'NOT_RUN',
        'productTests': 'NOT_RUN', 'publishable': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result, code = validate(args.root), 0
    except Exception as exc:
        result, code = {'status': 'FAIL', 'error': str(exc), 'publishable': False}, 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(code)
