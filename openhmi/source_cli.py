"""Offline project-source adapter; no application startup or publication."""
import argparse
import sys
import sqlite3

from fastapi import HTTPException
from pydantic import ValidationError
from .project_source import export_source, source_diagnostics, json_bytes, read_json, MAX_SOURCE
from .source_transfer import prepare_source_request, MAX_SOURCE_REQUEST
from .source_python import extract_python, PythonSourceError
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description='Read-only OpenHMI configuration source tools')
    commands = parser.add_subparsers(dest='command', required=True)
    export = commands.add_parser('export', help='Export the saved draft from SQLite to a new source directory')
    export.add_argument('database')
    export.add_argument('directory')
    export.add_argument('--handlers', type=Path, help='Copy explicitly authored action module without executing it')
    export.add_argument('--worker-handlers', type=Path, help='Copy explicitly authored worker module without executing it')
    export.add_argument('--secret-tag', action='append', default=[], metavar='NAME',
                        help='Export a string tag initial as a destination-only reference (repeatable; source v3)')
    validate = commands.add_parser('validate', help='Validate source offline without executing Python or connecting PLCs')
    validate.add_argument('directory')
    extract = commands.add_parser('extract-python', help='Copy declared Python bytes into a new review directory; never load them')
    extract.add_argument('directory')
    extract.add_argument('destination')
    prepare = commands.add_parser('prepare', help='Build a reviewed source transfer request without contacting the HMI')
    prepare.add_argument('directory')
    prepare.add_argument('--project-instance', required=True)
    prepare.add_argument('--reason', required=True)
    prepare.add_argument('--output', required=True)
    prepare.add_argument('--merge', action='store_true', help='Prepare ID-aware three-way reconciliation (requires source v2)')
    prepare.add_argument('--expected-revision', type=int, help='Current destination draft revision for merge review')
    prepare.add_argument('--choices', type=Path, help='JSON conflict-path choices: local or current')
    args = parser.parse_args(argv)
    if args.command == 'prepare' and args.merge and args.expected_revision is None:
        parser.error('--merge requires --expected-revision from the destination snapshot')
    if args.command == 'prepare' and args.choices and not args.merge:
        parser.error('--choices requires --merge')
    if args.command == 'validate':
        result = source_diagnostics(args.directory)
    else:
        try:
            if args.command == 'extract-python':
                receipt = extract_python(args.directory, args.destination)
                result = dict(version=1, valid=True, review=receipt, output=args.destination)
            elif args.command == 'prepare':
                choices = None
                if args.choices:
                    with args.choices.open('rb') as stream:
                        choices = read_json(stream.read(MAX_SOURCE + 1))
                body = prepare_source_request(args.directory, args.project_instance, args.reason, args.expected_revision,
                    reconciliation='merge' if args.merge else 'strict', choices=choices)
                raw = json_bytes(body.model_dump())
                if len(raw) > MAX_SOURCE_REQUEST:
                    raise ValueError('Source transfer exceeds its byte limit')
                with Path(args.output).open('xb') as stream:
                    stream.write(raw)
                result = dict(version=1, valid=True, project_id=body.source.project_id,
                              expected_revision=body.expected_revision, output=args.output)
            else:
                source = export_source(args.database, args.directory, secret_tags=args.secret_tag,
                    handlers=args.handlers, worker_handlers=args.worker_handlers)
                result = dict(version=1, valid=True, project_id=source.project_id, base_revision=source.base_revision)
        except (OSError, ValueError, sqlite3.Error, KeyError, TypeError, RecursionError, HTTPException) as error:
            if isinstance(error, PythonSourceError):
                diagnostics = [error.diagnostic()]
            elif isinstance(error, ValidationError):
                diagnostics = [dict(code='source.' + args.command + '.schema', severity='error',
                    location=list(item['loc']), message=item['msg'])
                    for item in error.errors(include_input=False, include_url=False)]
            else:
                message = str(error.detail) if isinstance(error, HTTPException) else str(error)
                diagnostics = [dict(code='source.' + args.command, severity='error', message=message)]
            result = dict(version=1, valid=False, diagnostics=diagnostics)
    sys.stdout.buffer.write(json_bytes(result))
    return 0 if result['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
