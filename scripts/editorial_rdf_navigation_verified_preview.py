"""Produce a local HTML preview only from freshly revalidated, pinned RDF sources.

Never accepts an externally supplied navigation JSON or connects to a web route.
The intermediate navigation JSON is temporary; publication and authority stay HOLD.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import tempfile

import editorial_rdf_navigation as navigation
import editorial_rdf_navigation_preview as preview

ROOT = Path(__file__).resolve().parents[1]


def run(output: Path, *, root: Path = ROOT) -> dict:
    """Fail closed; a renderer error cannot produce a partial public-looking file."""
    root, destination = root.resolve(), output.resolve()
    preview.require(output.suffix.lower() == '.html', 'VERIFIED_PREVIEW_HTML_ONLY')
    preview.require(not destination.is_relative_to(root), 'VERIFIED_PREVIEW_OUTSIDE_REPOSITORY')
    preview.require(not output.is_symlink() and not destination.exists(),
                    'VERIFIED_PREVIEW_OUTPUT_MUST_BE_NEW')
    preview.require(destination.parent.is_dir(), 'VERIFIED_PREVIEW_PARENT_MUST_EXIST')

    # The only accepted report comes from this very invocation's pinned source
    # preflight, original RDF/SHACL checking and isolated named-graph validation.
    # A temporary JSON is never uploaded, served, or reused between runs.
    with tempfile.TemporaryDirectory(prefix='sl-verified-nav-') as temp:
        temporary_json = Path(temp) / 'private-navigation.json'
        result = navigation.run(root, temporary_json)
        preview.require(temporary_json.is_file(), 'VERIFIED_PREVIEW_MISSING_SOURCE_OUTPUT')
        # Detect unexpected disagreements between returned and persisted evidence;
        # do not read an externally provided user file.
        persisted = preview.parse_private_json(temporary_json.read_text(encoding='utf-8'))
        preview.require(persisted == result, 'VERIFIED_PREVIEW_SOURCE_RESULT_DRIFT')
        html = preview.render(result)

    # Exclusive create prevents clobbering an existing file even when it appears
    # between the preflight and this write. Only delete our own partial output.
    created = False
    try:
        with destination.open('x', encoding='utf-8') as stream:
            created = True
            stream.write(html)
    except Exception:
        if created:
            destination.unlink(missing_ok=True)
        raise
    return {'status': 'LOCAL_VERIFIED_PREVIEW', 'file': str(destination),
            'navigationStatus': result['status'],
            'publicationDecision': 'HOLD',
            'rightsStatus': 'UNKNOWN',
            'namedGraphsPreserved': True}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='Fresh .html path outside the repository; no JSON input accepted')
    args = parser.parse_args(argv)
    try:
        result = run(args.output)
    except Exception as exc:
        print('VERIFIED_PREVIEW_NOT_CREATED: ' + type(exc).__name__ + ': ' + str(exc),
              file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
