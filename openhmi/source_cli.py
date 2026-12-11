"""Offline project-source adapter; no application startup or publication."""
import argparse
import sys
import sqlite3

from fastapi import HTTPException
from pydantic import ValidationError
from .project_source import export_source, source_diagnostics, json_bytes
from .source_transfer import prepare_source_request, MAX_SOURCE_REQUEST
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description='Read-only OpenHMI configuration source tools')
    commands = parser.add_subparsers(dest='command', required=True)
    export = commands.add_parser('export', help='Export the saved draft from SQLite to a new source directory')
    export.add_argument('database')
    export.add_argument('directory')
    validate = commands.add_parser('validate', help='Validate source offline without executing Python or connecting PLCs')
    validate.add_argument('directory')
    prepare = commands.add_parser('prepare', help='Build a reviewed source transfer request without contacting the HMI')
    prepare.add_argument('directory')
    prepare.add_argument('--project-instance', required=True)
    prepare.add_argument('--reason', required=True)
    prepare.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    if args.command == 'validate':
        result = source_diagnostics(args.directory)
    else:
        try:
            if args.command == 'prepare':
                body = prepare_source_request(args.directory, args.project_instance, args.reason)
                raw = json_bytes(body.model_dump())
                if len(raw) > MAX_SOURCE_REQUEST:
                    raise ValueError('Source transfer exceeds its byte limit')
                with Path(args.output).open('xb') as stream:
                    stream.write(raw)
                result = dict(version=1, valid=True, project_id=body.source.project_id,
                              expected_revision=body.expected_revision, output=args.output)
            else:
                source = export_source(args.database, args.directory)
                result = dict(version=1, valid=True, project_id=source.project_id, base_revision=source.base_revision)
        except (OSError, ValueError, sqlite3.Error, KeyError, TypeError, RecursionError, HTTPException) as error:
            message = 'Project schema is invalid' if isinstance(error, ValidationError) else str(error.detail) if isinstance(error, HTTPException) else str(error)
            result = dict(version=1, valid=False, diagnostics=[dict(code='source.' + args.command, severity='error', message=message)])
    sys.stdout.buffer.write(json_bytes(result))
    return 0 if result['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
