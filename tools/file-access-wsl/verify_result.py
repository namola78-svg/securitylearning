"""Read-only consistency verification of the pinned packet and returned evidence ZIP.

Hashes and internal consistency do not authenticate execution or certify a system.
Exit 0=PASS, 2=PARTIAL, 1=FAIL/INVALID. No extraction or execution of ZIP content.
"""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

PACKET_SHA256 = 'a2e837c9c5396c8c79f2d884793652ea858992b0921a5461baa0a542fd8f0195'
COMMIT = '95e007848d7abf583db7ca37464716c7e1530198'
CONTENT_HEAD = '6f63abd7a9d3eb783f3e75e023a3b7549752b785'
TOP = 'SecurityLearning-WSL-Run-20261025/'
PACKAGE = 'content/drafts/info-sec-industrial-engineer/file-access/learning-package.json'
MEMBERS = {'receipt.json', 'os-result.json', 'packet-manifest.json', 'evidence-sha256.json',
           'unittest.stdout.log', 'unittest.stderr.log', 'os.stderr.log'}


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key: '+key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError('non-finite JSON value: '+value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def archive_members(raw):
    require(len(raw) <= 5_000_000, 'archive too large')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        require(len(infos) <= 32, 'too many members')
        names = [i.filename for i in infos]
        require(len(names) == len(set(names)), 'duplicate ZIP member')
        require(sum(i.file_size for i in infos) <= 2_000_000, 'expanded archive too large')
        require(all(not i.is_dir() and not i.flag_bits & 1 for i in infos), 'directory/encrypted member rejected')
        return {name: archive.read(name) for name in names}


def selected(actor, item):
    mode = int(item['mode'], 8)
    if actor['fsuid'] == item['owner']:
        return 'owner', mode >> 6 & 7
    if item['group'] in [actor['fsgid'], *actor['supplementaryGroups']]:
        return 'group', mode >> 3 & 7
    return 'other', mode & 7


def comparison(raw, expected):
    actual = raw['allowed']
    require(actual is None or type(actual) is bool, 'non-boolean observation')
    if actual is True:
        require(raw.get('errno') is None, 'successful observation with errno')
    elif actual is False:
        require(raw.get('errno') == 'EACCES', 'unsupported denial classified as model denial')
    else:
        require(raw.get('status') == 'NOT_RUN' and isinstance(raw.get('errno'), str) and raw['errno'] != 'EACCES', 'unknown observation missing NOT_RUN errno')
    return dict(expected=expected, actual=actual,
                status='NOT_RUN' if actual is None else ('PASS' if actual is expected else 'FAIL'), errno=raw.get('errno'))


def priority(statuses):
    return 'FAIL' if 'FAIL' in statuses else ('NOT_RUN' if 'NOT_RUN' in statuses else 'PASS')


def mapping(rows):
    require(isinstance(rows, list) and rows, 'ID map missing')
    require(all(len(row) == 3 and all(type(v) is int and v >= 0 for v in row) and row[2] > 0 for row in rows), 'invalid ID map')
    return lambda value: any(start <= value < start+count for start, _, count in rows)


def validate_exact(case, fixture, env):
    require(case['code'] == fixture['code'], 'fixture order/identity mismatch')
    if 'decisionComparisons' not in case:
        require(case['status'] in {'NOT_RUN', 'FAIL'} and isinstance(case.get('reason'), str), 'unexplained incomplete case')
        require(not any(k in case for k in ['read', 'write', 'identity', 'directorySearch']), 'unclassified access observations')
        return dict(PASS=0, FAIL=0, NOT_RUN=2)
    actor, current = fixture['actor'], case['identity']
    require(all(type(v) is int for v in [*current['uid'], *current['gid'], *current['groups'], current['fsuid'], current['fsgid']]), 'non-integer identity')
    require(current['uid'] == [actor['fsuid']]*3 and current['gid'] == [actor['fsgid']]*3, 'actor real/effective/saved ID mismatch')
    require(current['fsuid'] == actor['fsuid'] and current['fsgid'] == actor['fsgid'], 'filesystem identity mismatch')
    require(current['groups'] == sorted(actor['supplementaryGroups']), 'supplementary group mismatch')
    require(current['capabilities'] == dict(effective=0, permitted=0, inheritable=0), 'child has capabilities')
    require(all(type(v) is int for v in current['capabilities'].values()), 'non-integer capability mask')
    require(type(current['noNewPrivileges']) is int and current['noNewPrivileges'] == 1, 'no_new_privs unverified')
    uid_map, gid_map = mapping(env['uidMap']), mapping(env['gidMap'])
    objects = [*fixture['directories'], fixture['file']]
    require(all(uid_map(v) for v in [actor['fsuid'], *(d['owner'] for d in objects)]), 'claimed UID is unmapped')
    require(all(gid_map(v) for v in [actor['fsgid'], *actor['supplementaryGroups'], *(d['group'] for d in objects)]), 'claimed GID is unmapped')
    metadata = case['objectMetadata']
    require(len(metadata) == len(objects) and len({m['path'] for m in metadata}) == len(objects), 'object metadata missing/duplicated')
    require({m['path'] for m in metadata} == {d['path'] for d in objects}, 'object paths mismatch')
    for item in objects:
        observed = next(m for m in metadata if m['path'] == item['path'])
        require(all(type(observed[k]) is int for k in ['owner', 'group', 'device']), 'non-integer inode metadata')
        require(all(observed[k] == item[k] for k in ['owner', 'group', 'mode']), 'object mode/owner/group mismatch')
        require(observed['type'] == ('regular' if item is fixture['file'] else 'directory'), 'object type mismatch')
        require(isinstance(observed['xattrNames'], list) and not {'system.posix_acl_access', 'system.posix_acl_default', 'security.capability'}.intersection(observed['xattrNames']), 'excluded ACL/capability xattr')
    expected_search, prefix = [], True
    for directory in fixture['directories']:
        prefix = prefix and bool(selected(actor, directory)[1] & 1)
        expected_search.append(prefix)
    searches = case['directorySearch']
    require([s['path'] for s in searches] == [d['path'] for d in fixture['directories']], 'directory observation paths mismatch')
    directories = [comparison(raw, expected) for raw, expected in zip(searches, expected_search)]
    decisions = dict(read=comparison(case['read'], fixture['expectedReadInModel']),
                     write=comparison(case['write'], fixture['expectedWriteContentInModel']))
    require(case['decisionComparisons'] == decisions and case['directoryComparisons'] == directories, 'stored comparisons contradict observations')
    require(case['fileClassFromVerifiedMetadata'] == fixture['expectedFileClass'], 'applied class mismatch')
    require(case['status'] == priority([v['status'] for v in [*decisions.values(), *directories]]), 'case status masks mismatch or missing observation')
    return {status: sum(v['status'] == status for v in decisions.values()) for status in ['PASS', 'FAIL', 'NOT_RUN']}


def verify(packet_raw, result_raw):
    require(sha(packet_raw) == PACKET_SHA256, 'untrusted packet bytes')
    packet, files = archive_members(packet_raw), archive_members(result_raw)
    require(set(files) == MEMBERS, 'unexpected/missing result members')
    hashes = strict_json(files['evidence-sha256.json'])
    require(set(hashes) == MEMBERS-{'evidence-sha256.json'}, 'evidence hash coverage mismatch')
    require(all(sha(files[name]) == expected for name, expected in hashes.items()), 'evidence hash mismatch')
    require(files['packet-manifest.json'] == packet[TOP+'packet-manifest.json'], 'returned manifest differs from trusted packet')
    manifest = strict_json(files['packet-manifest.json'])
    receipt, report = strict_json(files['receipt.json']), strict_json(files['os-result.json'])
    expected_sources = {name: item['sha256'] for name, item in manifest['inputs'].items()}
    require(receipt['format'] == 'securitylearning.wsl-file-access-handoff.v1' and receipt['regressionCommit'] == COMMIT, 'receipt identity mismatch')
    require(receipt['sourceSha256'] == expected_sources and receipt['runnerSha256'] == manifest['runnerSha256'], 'source/runner identity mismatch')
    for key in ['sourceUnchanged', 'packetUnchanged', 'matchingRegressionCode', 'stagingDirectoryRemoved']:
        require(receipt[key] is True, 'unverified preservation/cleanup: '+key)
    for item in [receipt, report]:
        require(item['publishable'] is False and item.get('publicationDecision', item.get('operationalDecision')) == 'HOLD', 'publication boundary changed')
        require(item['rightsStatus'] == 'UNKNOWN' and item['officialMappingApproval'] == 'HOLD', 'rights/mapping boundary changed')
    require(receipt['operationalCertification'] is False, 'operational certification claim')
    require(receipt['unittestProcess'] == dict(exit=0, timedOut=False), 'unit process incomplete')
    require(type(receipt['unittestProcess']['exit']) is int and type(receipt['osProcess']['exit']) is int, 'non-integer exit code')
    require(receipt['osProcess']['timedOut'] is False, 'OS process timed out')
    test_ast = ast.parse(packet[TOP+'source/tests/test_file_access_os_regression.py'])
    expected_tests = {n.name for n in ast.walk(test_ast) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')}
    log = files['unittest.stderr.log'].decode()
    passed = re.findall(r'^(test_[a-z0-9_]+) \(test_file_access_os_regression\.ContractTests\.\1\) \.\.\. ok$', log, re.M)
    require(len(passed) == len(expected_tests) == 26 and set(passed) == expected_tests, 'unit test coverage missing/duplicated/skipped')
    require(re.search(r'\nRan 26 tests in [^\n]+\n\nOK\s*\Z', log) is not None, 'unit summary not fully passing')
    require(not re.search(r'^(FAILED|ERROR:|FAIL:|Traceback)', log, re.M), 'unit log contains contradictory failure')
    require(files['unittest.stdout.log'] == b'' and files['os.stderr.log'] == b'', 'unexpected diagnostic output needs review')
    require(report['format'] == 'securitylearning.file-access-os-regression.v1' and report['pinnedHead'] == CONTENT_HEAD, 'OS report identity mismatch')
    require(report['scriptSha256'] == expected_sources['scripts/file_access_os_regression.py'], 'OS code hash mismatch')
    require(report['packageSha256'] == expected_sources[PACKAGE] and report['packageBlob'] == manifest['inputs'][PACKAGE]['gitBlob'], 'OS input identity mismatch')
    env = report['environment']
    require(env['system'] == 'Linux' and env['release'] == receipt['kernel'] and env['python'] == receipt['python'], 'environment claims inconsistent')
    require(receipt['wslKernelObserved'] is ('microsoft' in receipt['kernel'].lower()), 'WSL kernel marker inconsistent')
    fixtures = strict_json(packet[TOP+'source/'+PACKAGE])['permissionContract']['fixtures']
    arithmetic = []
    for f in fixtures:
        kind, bits = selected(f['actor'], f['file'])
        search = all(selected(f['actor'], d)[1] & 1 for d in f['directories'])
        arithmetic.append(dict(code=f['code'], fileClass=kind, pathSearchInModel=bool(search), read=bool(search and bits & 4), write=bool(search and bits & 2)))
    require(report['arithmetic'] == dict(status='PASS', decisions=12, fixtures=arithmetic), 'arithmetic results mismatch')
    require(len(report['osFixtures']) == len(fixtures) == 6, 'exact fixture coverage mismatch')
    counts = dict(PASS=0, FAIL=0, NOT_RUN=0)
    for case, fixture in zip(report['osFixtures'], fixtures):
        for key, value in validate_exact(case, fixture, env).items():
            counts[key] += value
    require((report['exactDecisionsPassed'], report['exactDecisionsFailed'], report['exactDecisionsNotRun']) == (counts['PASS'], counts['FAIL'], counts['NOT_RUN']), 'claimed exact decision counts mismatch')
    supplemental = report['supplementalOwnerControls']
    require(supplemental['scope'] == 'CURRENT_OWNER_REMAPPED_SUPPLEMENTAL_ONLY_NOT_T1_T6', 'supplemental scope changed')
    require(supplemental['status'] in {'PASS', 'FAIL', 'NOT_RUN'}, 'invalid supplemental status')
    # Supplemental success can never replace original fixture decisions.
    has_failure = any(c['status'] == 'FAIL' for c in report['osFixtures']) or supplemental['status'] == 'FAIL'
    model_status = 'FAIL' if has_failure else ('PASS' if all(c['status'] == 'PASS' for c in report['osFixtures']) else 'PARTIAL')
    require(report['status'] == model_status and receipt['status'] == model_status, 'overall status masks failed or missing exact cases')
    require(receipt['osProcess']['exit'] == {'PASS':0, 'PARTIAL':2, 'FAIL':1}[model_status], 'OS exit code contradicts result')
    status = 'PARTIAL' if model_status == 'PASS' and not receipt['wslKernelObserved'] else model_status
    return dict(status=status, consistency='PASS', exactDecisions=counts,
                wslKernelReported=receipt['wslKernelObserved'], executionAttested=False,
                sourceCommit=COMMIT, resultSha256=sha(result_raw), packetSha256=PACKET_SHA256,
                verifiedTestRecords=26, operationalCertification=False, publicationDecision='HOLD', publishable=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    parser.add_argument('--packet', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify(args.packet.read_bytes(), args.result.read_bytes())
    except Exception as exc:
        result = dict(status='INVALID', detail=str(exc), executionAttested=False, publicationDecision='HOLD', publishable=False)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'PASS' else (2 if result['status'] == 'PARTIAL' else 1)


if __name__ == '__main__':
    sys.exit(main())
