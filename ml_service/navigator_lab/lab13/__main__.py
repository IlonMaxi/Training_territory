import argparse
import json
import sys

from .module import AlphaNavigatorModule, ContractError, DEFAULT_CONFIG_PATH
from .record_demo import RESULTS_DIR, main as record_main
from .server import serve


def run_query_cli(text, role=None, simulate_failure=False, config_path=DEFAULT_CONFIG_PATH):
    module = AlphaNavigatorModule.from_config(config_path, simulate_failure=simulate_failure)
    payload = {'text': text}
    if role is not None:
        payload['role'] = role
    try:
        out = {'http_status': 200, 'output': module.evaluate(payload)}
    except ContractError as exc:
        out = {'http_status': exc.http_status, 'output': exc.to_dict()}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out['http_status'] == 200 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m navigator_lab.lab13')
    sub = parser.add_subparsers(dest='command', required=True)

    run_cmd = sub.add_parser('run')
    run_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))
    run_cmd.add_argument('--output-dir', default=str(RESULTS_DIR))
    run_cmd.add_argument('--no-gif', action='store_true')

    query_cmd = sub.add_parser('query')
    query_cmd.add_argument('--text', required=True)
    query_cmd.add_argument('--role', default=None)
    query_cmd.add_argument('--simulate-failure', action='store_true')
    query_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))

    serve_cmd = sub.add_parser('serve')
    serve_cmd.add_argument('--host', default=None)
    serve_cmd.add_argument('--port', type=int, default=None)
    serve_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))
    serve_cmd.add_argument('--simulate-failure', action='store_true')
    serve_cmd.add_argument('--open', action='store_true')

    demo_cmd = sub.add_parser('demo')
    demo_cmd.add_argument('--host', default=None)
    demo_cmd.add_argument('--port', type=int, default=None)
    demo_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))
    demo_cmd.add_argument('--simulate-failure', action='store_true')

    args = parser.parse_args(argv)
    if args.command == 'run':
        rec_argv = ['--config', args.config, '--output-dir', args.output_dir]
        if args.no_gif:
            rec_argv.append('--no-gif')
        return record_main(rec_argv)
    if args.command == 'query':
        return run_query_cli(
            text=args.text,
            role=args.role,
            simulate_failure=args.simulate_failure,
            config_path=args.config,
        )
    should_open = True if args.command == 'demo' else bool(args.open)
    serve(
        host=args.host,
        port=args.port,
        config_path=args.config,
        simulate_failure=args.simulate_failure,
        open_browser=should_open,
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
