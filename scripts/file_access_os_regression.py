"""Owned synthetic Linux DAC regression; never an operational safety certificate.

Exit 0: exact fixtures PASS. Exit 1: mismatch/error. Exit 2: NOT_RUN/PARTIAL.
No accounts, namespaces, mounts, network, sudo or existing file permissions changed.
Exact backend needs existing numeric ID mappings and chroot/chown/setid abilities.
"""
import argparse
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import select
import signal
import stat
import sys
import tempfile
import time

PACKAGE = 'content/drafts/info-sec-industrial-engineer/file-access/learning-package.json'
PINNED_HEAD = '6f63abd7a9d3eb783f3e75e023a3b7549752b785'
PINNED_BLOB = '681329256eb7e141fe3dde058b44948910004366'
PAYLOAD = b'synthetic-file-access\n'


class Unavailable(Exception):
    pass


def require(condition, message):
    if not condition:
        raise ValueError(message)


def selected(actor, item):
    bits = int(item['mode'], 8)
    if actor['fsuid'] == item['owner']:
        return 'owner', bits >> 6 & 7
    if item['group'] in [actor['fsgid'], *actor['supplementaryGroups']]:
        return 'group', bits >> 3 & 7
    return 'other', bits & 7


def validate_contract(contract):
    """Refuse changed assumptions/path shape before privileged fixture construction."""
    require(contract['scope'] == 'SYNTHETIC_BASIC_MODE_ARITHMETIC_ONLY', 'scope changed')
    require(contract['caseIndependence'] == 'BASELINE_PLUS_DECLARED_CHANGE_NOT_SEQUENTIAL', 'independence changed')
    for key, expected in [('knownAbsolutePath', True), ('existingRegularFileOnly', True),
                          ('aclAndSpecialBitsIncluded', False), ('capabilityBypassIncluded', False),
                          ('kernelAccessTestsRun', False)]:
        require(contract[key] is expected, 'assumption changed: ' + key)
    require(contract['operationalDecision'] == 'HOLD', 'HOLD changed')
    require([f['code'] for f in contract['fixtures']] == ['T1', 'T2', 'T3', 'T4', 'T5', 'T6'], 'fixture set changed')
    rows = []
    for f in contract['fixtures']:
        require([d['path'] for d in f['directories']] == ['/', '/training-room', '/training-room/reports'], 'directory paths changed')
        require(f['file']['path'] == '/training-room/reports/summary.txt', 'file path changed')
        actor = f['actor']
        for value in [actor['fsuid'], actor['fsgid'], *actor['supplementaryGroups']]:
            require(type(value) is int and 0 < value < 2**31, 'nonzero numeric actor ID required')
        for item in [*f['directories'], f['file']]:
            require(re.fullmatch(r'0[0-7]{3}', item['mode']) is not None, 'basic 9 bits required')
            require(all(type(item[k]) is int and 0 <= item[k] < 2**31 for k in ['owner', 'group']), 'numeric object ID required')
            require('..' not in PurePosixPath(item['path']).parts, 'unsafe path')
        kind, bits = selected(actor, f['file'])
        search = all(selected(actor, d)[1] & 1 for d in f['directories'])
        read, write = bool(search and bits & 4), bool(search and bits & 2)
        require(kind == f['expectedFileClass'], f['code'] + ': category mismatch')
        require(type(f['expectedReadInModel']) is bool and read is f['expectedReadInModel'], f['code'] + ': read mismatch')
        require(type(f['expectedWriteContentInModel']) is bool and write is f['expectedWriteContentInModel'], f['code'] + ': write mismatch')
        rows.append(dict(code=f['code'], fileClass=kind, pathSearchInModel=bool(search), read=read, write=write))
    return rows


class CapHeader(ctypes.Structure):
    _fields_ = [('version', ctypes.c_uint32), ('pid', ctypes.c_int)]


class CapData(ctypes.Structure):
    _fields_ = [('effective', ctypes.c_uint32), ('permitted', ctypes.c_uint32), ('inheritable', ctypes.c_uint32)]


def identity(libc):
    header, data = CapHeader(0x20080522, 0), (CapData * 2)()
    if libc.capget(ctypes.byref(header), data) != 0:
        raise Unavailable('capget unavailable')
    caps = {name: sum(getattr(data[i], name) << (32*i) for i in range(2)) for name in ['effective', 'permitted', 'inheritable']}
    return dict(uid=list(os.getresuid()), gid=list(os.getresgid()), groups=sorted(os.getgroups()),
                fsuid=libc.setfsuid(ctypes.c_uint(-1)), fsgid=libc.setfsgid(ctypes.c_uint(-1)),
                capabilities=caps, noNewPrivileges=libc.prctl(39, 0, 0, 0, 0))


def harden(libc):
    # Child only: clear ambient/capability sets and prohibit privilege gain on exec.
    if libc.prctl(47, 4, 0, 0, 0) != 0:
        raise Unavailable('ambient capability clearing unavailable')
    header, data = CapHeader(0x20080522, 0), (CapData * 2)()
    if libc.capset(ctypes.byref(header), data) != 0:
        raise Unavailable('capability clearing unavailable')
    if libc.prctl(38, 1, 0, 0, 0) != 0:
        raise Unavailable('no_new_privs unavailable')
    result = identity(libc)
    if any(result['capabilities'].values()) or result['noNewPrivileges'] != 1:
        raise Unavailable('DAC privilege precondition unverified')
    return result


def observed(path, operation):
    """Perform real syscalls; only EACCES is a modelled permission denial."""
    try:
        if operation == 'search':
            previous = os.getcwd()
            try:
                os.chdir(path)
            finally:
                os.chdir(previous)
        else:
            flags = os.O_RDONLY if operation == 'read' else os.O_WRONLY
            fd = os.open(path, flags | os.O_NOFOLLOW | os.O_CLOEXEC)
            try:
                if operation == 'read':
                    require(os.read(fd, len(PAYLOAD)+1) == PAYLOAD, 'wrong read bytes')
                else:
                    require(os.write(fd, b'X') == 1, 'short content write')
            finally:
                os.close(fd)
        return dict(allowed=True, errno=None)
    except OSError as exc:
        if exc.errno == errno.EACCES:
            return dict(allowed=False, errno='EACCES')
        return dict(allowed=None, errno=errno.errorcode.get(exc.errno, str(exc.errno)), status='NOT_RUN')


def compare_observation(observation, expected):
    require(type(expected) is bool, 'boolean expected result required')
    actual = observation['allowed']
    require(actual is None or type(actual) is bool, 'boolean or unknown observation required')
    status = 'NOT_RUN' if actual is None else ('PASS' if actual is expected else 'FAIL')
    return dict(expected=expected, actual=actual, status=status, errno=observation.get('errno'))


def assess_case(read, write, searches, expected_read, expected_write, expected_search):
    require(len(searches) == len(expected_search), 'search comparison count mismatch')
    decisions = dict(read=compare_observation(read, expected_read),
                     write=compare_observation(write, expected_write))
    directories = [compare_observation(actual, expected) for actual, expected in zip(searches, expected_search)]
    statuses = [item['status'] for item in [*decisions.values(), *directories]]
    # Known contradictions must survive unrelated missing observations.
    status = 'FAIL' if 'FAIL' in statuses else ('NOT_RUN' if 'NOT_RUN' in statuses else 'PASS')
    return dict(status=status, decisionComparisons=decisions, directoryComparisons=directories)


def decision_counts(cases):
    counts = dict(PASS=0, FAIL=0, NOT_RUN=0)
    for case in cases:
        comparisons = case.get('decisionComparisons')
        if comparisons is None:
            # Setup/identity/harness failures establish neither access outcome.
            counts['NOT_RUN'] += 2
        else:
            require(set(comparisons) == {'read', 'write'}, 'read/write comparisons required')
            for item in comparisons.values():
                require(item['status'] in counts, 'invalid decision status')
                counts[item['status']] += 1
    return counts


def child_call(callback, timeout=10):
    """Fork in-memory code, bounded pipe/timeout; parent credentials never change."""
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(read_fd)
        try:
            result = callback()
        except (OSError, Unavailable) as exc:
            result = dict(status='NOT_RUN', reason=type(exc).__name__, errno=getattr(exc, 'errno', None), detail=str(exc))
        except Exception as exc:
            result = dict(status='FAIL', reason=type(exc).__name__, detail=str(exc))
        raw = json.dumps(result).encode()
        try:
            while raw:
                raw = raw[os.write(write_fd, raw):]
        finally:
            os.close(write_fd)
            os._exit(0)
    os.close(write_fd)
    raw, deadline = b'', time.monotonic() + timeout
    try:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([read_fd], [], [], max(0, remaining))[0]:
                os.kill(pid, signal.SIGKILL)
                raise RuntimeError('child timeout')
            chunk = os.read(read_fd, 65536)
            if not chunk:
                break
            raw += chunk
            require(len(raw) < 1024*1024, 'child report too large')
        _, status = os.waitpid(pid, 0)
        pid = None
        require(os.waitstatus_to_exitcode(status) == 0, 'child terminated unexpectedly')
        return json.loads(raw)
    finally:
        os.close(read_fd)
        if pid is not None:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(pid, 0)


def metadata(path):
    st = path.lstat()
    require(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode), 'unexpected fixture type')
    try:
        attrs = sorted(os.listxattr(path, follow_symlinks=False))
    except OSError as exc:
        raise Unavailable('xattr inspection unavailable: ' + str(exc.errno)) from exc
    if any(a in attrs for a in ['system.posix_acl_access', 'system.posix_acl_default', 'security.capability']):
        raise Unavailable('ACL/capability xattr present')
    if os.statvfs(path).f_flag & os.ST_RDONLY:
        raise Unavailable('read-only filesystem')
    return dict(owner=st.st_uid, group=st.st_gid, mode=f'{stat.S_IMODE(st.st_mode):04o}',
                type='directory' if stat.S_ISDIR(st.st_mode) else 'regular', xattrNames=attrs, device=st.st_dev)


def make_tree(root, directories, file, exact):
    # root is freshly allocated with mkdtemp; every mutation stays beneath it.
    paths = []
    for item in directories:
        path = root / item['path'].lstrip('/')
        if path != root:
            path.mkdir(mode=0o700)
        paths.append((path, item))
    target = root / file['path'].lstrip('/')
    target.write_bytes(PAYLOAD)
    paths.append((target, file))
    # Children are constructed first; restrictive modes are applied only afterwards.
    info = []
    for path, item in reversed(paths):
        if exact:
            os.chown(path, item['owner'], item['group'])
        os.chmod(path, int(item['mode'], 8))
        actual = metadata(path)
        expected_owner = item['owner'] if exact else os.geteuid()
        expected_group = item['group'] if exact else os.getegid()
        require((actual['owner'], actual['group'], actual['mode']) == (expected_owner, expected_group, item['mode']), 'fixture metadata mismatch')
        info.append(dict(path=item['path'], **actual))
    return target, info


def restore_tree(root):
    # Only known owned fixture paths. No traversal of supplied paths or symlinks.
    for relative in ['', 'training-room', 'training-room/reports']:
        path = root / relative
        if path.exists():
            os.chmod(path, 0o700)
    target = root / 'training-room/reports/summary.txt'
    if target.exists():
        os.chmod(target, 0o600)


def id_mapped(value, mapping):
    return any(start <= value < start+count for start, _, count in mapping)


def exact_fixture(fixture, env, libc):
    actor = fixture['actor']
    uid_ids = [actor['fsuid'], *(d['owner'] for d in fixture['directories']), fixture['file']['owner']]
    gid_ids = [actor['fsgid'], *actor['supplementaryGroups'], *(d['group'] for d in fixture['directories']), fixture['file']['group']]
    if not all(id_mapped(v, env['uidMap']) for v in uid_ids) or not all(id_mapped(v, env['gidMap']) for v in gid_ids):
        return dict(code=fixture['code'], status='NOT_RUN', decisionsNotRun=2, reason='REQUIRED_UID_GID_UNMAPPED')
    if os.geteuid() != 0:
        return dict(code=fixture['code'], status='NOT_RUN', decisionsNotRun=2, reason='EXACT_BACKEND_REQUIRES_EXISTING_CHROOT_CHOWN_SETID_CAPABILITIES')
    with tempfile.TemporaryDirectory(prefix='sl-file-access-exact-') as name:
        root = Path(name)
        try:
            target, info = make_tree(root, fixture['directories'], fixture['file'], True)
            def run():
                os.chroot(root)
                os.chdir('/')
                os.setgroups(actor['supplementaryGroups'])
                os.setresgid(actor['fsgid'], actor['fsgid'], actor['fsgid'])
                os.setresuid(actor['fsuid'], actor['fsuid'], actor['fsuid'])
                current = harden(libc)
                require(current['uid'] == [actor['fsuid']]*3 and current['gid'] == [actor['fsgid']]*3, 'setid mismatch')
                require(current['fsuid'] == actor['fsuid'] and current['fsgid'] == actor['fsgid'], 'fsid mismatch')
                require(current['groups'] == sorted(actor['supplementaryGroups']), 'group mismatch')
                searches = [dict(path=d['path'], **observed(d['path'], 'search')) for d in fixture['directories']]
                read = observed(fixture['file']['path'], 'read')
                write = observed(fixture['file']['path'], 'write')
                expected_search = []
                traversable = True
                for d in fixture['directories']:
                    traversable = traversable and bool(selected(actor, d)[1] & 1)
                    expected_search.append(traversable)
                assessment = assess_case(read, write, searches, fixture['expectedReadInModel'],
                                         fixture['expectedWriteContentInModel'], expected_search)
                return dict(**assessment, identity=current, directorySearch=searches, read=read, write=write,
                            fileClassFromVerifiedMetadata=selected(actor, fixture['file'])[0])
            result = child_call(run)
            # Reading the final bytes is a parent cleanup check, after restoring access.
            restore_tree(root)
            if result.get('write', {}).get('allowed') is not None:
                expected = b'X'+PAYLOAD[1:] if result['write']['allowed'] else PAYLOAD
                require(target.read_bytes() == expected, 'post-write bytes mismatch')
            return dict(code=fixture['code'], objectMetadata=info, **result)
        except (OSError, Unavailable) as exc:
            return dict(code=fixture['code'], status='NOT_RUN', decisionsNotRun=2,
                        reason='EXACT_SETUP_UNAVAILABLE', errno=getattr(exc, 'errno', None), detail=str(exc))
        finally:
            restore_tree(root)


def owner_controls(libc):
    """Supplemental current-owner controls, NEVER substitute exact fixture results."""
    results = []
    for digit in range(8):
        for search in [False, True]:
            with tempfile.TemporaryDirectory(prefix='sl-file-access-owner-') as name:
                root = Path(name)
                directories = [dict(path='/', mode='0700'), dict(path='/training-room', mode='0700'),
                               dict(path='/training-room/reports', mode='0100' if search else '0400')]
                file = dict(path='/training-room/reports/summary.txt', mode=f'{(digit << 6) | 0o66:04o}')
                try:
                    target, info = make_tree(root, directories, file, False)
                    expected_read, expected_write = bool(search and digit & 4), bool(search and digit & 2)
                    def run():
                        current = harden(libc)
                        require(current['fsuid'] == os.geteuid() and current['fsgid'] == os.getegid(), 'fsid mismatch')
                        read, write = observed(str(target), 'read'), observed(str(target), 'write')
                        path_search = observed(str(target.parent), 'search')
                        assessment = assess_case(read, write, [path_search], expected_read, expected_write, [search])
                        return dict(**assessment, identity=current, read=read, write=write, directorySearch=path_search)
                    result = child_call(run)
                    restore_tree(root)
                    if result.get('write', {}).get('allowed') is not None:
                        require(target.read_bytes() == (b'X'+PAYLOAD[1:] if result['write']['allowed'] else PAYLOAD), 'control write bytes mismatch')
                    results.append(dict(ownerDigit=digit, directorySearchExpected=search, expectedRead=expected_read,
                                        expectedWrite=expected_write, metadata=info, **result))
                except (OSError, Unavailable) as exc:
                    results.append(dict(status='NOT_RUN', reason=str(exc)))
                finally:
                    restore_tree(root)
    counts = decision_counts(results)
    return dict(scope='CURRENT_OWNER_REMAPPED_SUPPLEMENTAL_ONLY_NOT_T1_T6', cases=results,
                status='FAIL' if any(r['status'] == 'FAIL' for r in results) else ('PASS' if all(r['status'] == 'PASS' for r in results) else 'NOT_RUN'),
                decisionsPassed=counts['PASS'], decisionsFailed=counts['FAIL'], decisionsNotRun=counts['NOT_RUN'])


def run(root):
    raw = (root / PACKAGE).read_bytes()
    blob = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    require(blob == PINNED_BLOB, 'pinned package blob changed; review new input explicitly')
    package = json.loads(raw)
    arithmetic = validate_contract(package['permissionContract'])
    result = dict(format='securitylearning.file-access-os-regression.v1', pinnedHead=PINNED_HEAD,
                  packageBlob=blob, packageSha256=hashlib.sha256(raw).hexdigest(),
                  scriptSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  arithmetic=dict(status='PASS', decisions=12, fixtures=arithmetic),
                  operationalDecision='HOLD', rightsStatus='UNKNOWN', officialMappingApproval='HOLD', publishable=False,
                  exclusions=['ACL', 'special bits', 'privilege bypass', 'symlinks', 'extra security policy certification',
                              'races', 'create/delete/rename/execute/list', 'production safety', 'all filesystems'])
    if platform.system() != 'Linux' or not hasattr(os, 'fork'):
        result.update(status='NOT_RUN', exactDecisionsPassed=0, exactDecisionsFailed=0, exactDecisionsNotRun=12,
                      osFixtures=[dict(code=f['code'], status='NOT_RUN', reason='LINUX_FORK_REQUIRED') for f in package['permissionContract']['fixtures']])
        return result
    libc = ctypes.CDLL(None, use_errno=True)
    env = dict(system=platform.system(), release=platform.release(), python=platform.python_version(),
               parentIdentity=identity(libc),
               uidMap=[list(map(int, line.split())) for line in Path('/proc/self/uid_map').read_text().splitlines()],
               gidMap=[list(map(int, line.split())) for line in Path('/proc/self/gid_map').read_text().splitlines()],
               additionalSecurityPolicies='NOT_CERTIFIED; denials other than EACCES => NOT_RUN; mismatch => FAIL')
    result['environment'] = env
    result['osFixtures'] = [exact_fixture(f, env, libc) for f in package['permissionContract']['fixtures']]
    result['supplementalOwnerControls'] = owner_controls(libc)
    statuses = [f['status'] for f in result['osFixtures']]
    counts = decision_counts(result['osFixtures'])
    result['exactDecisionsPassed'] = counts['PASS']
    result['exactDecisionsFailed'] = counts['FAIL']
    result['exactDecisionsNotRun'] = counts['NOT_RUN']
    result['status'] = 'FAIL' if 'FAIL' in statuses or result['supplementalOwnerControls']['status'] == 'FAIL' else ('PASS' if all(s == 'PASS' for s in statuses) else 'PARTIAL')
    require((root / PACKAGE).read_bytes() == raw, 'input changed during execution')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = run(args.root.resolve())
    except Exception as exc:
        result = dict(status='FAIL', reason=type(exc).__name__, detail=str(exc), operationalDecision='HOLD', publishable=False)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'PASS' else (2 if result['status'] in ['PARTIAL', 'NOT_RUN'] else 1)


if __name__ == '__main__':
    sys.exit(main())
