import argparse
import json
import sys

from ..lab13.module import DEFAULT_CONFIG_PATH
from .pilot import RESULTS_DIR, run_lab15_pilot


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m navigator_lab.lab15')
    sub = parser.add_subparsers(dest='command', required=True)

    run_cmd = sub.add_parser('run')
    run_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))
    run_cmd.add_argument('--output-dir', default=str(RESULTS_DIR))

    args = parser.parse_args(argv)
    if args.command == 'run':
        res = run_lab15_pilot(output_dir=args.output_dir, config_path=args.config)
        brief = {
            'walkthrough_path': res['walkthrough_path'],
            'walkthrough_sha16': res['walkthrough_sha16'],
            'summary_path': res['summary_path'],
            'summary_sha16': res['summary_sha16'],
            'is_simulated_pilot': res['summary_doc']['is_simulated_pilot'],
            'real_users_tested': res['summary_doc']['real_users_tested'],
            'sessions_count': res['summary_doc']['sessions_count'],
            'task_outcomes': res['summary_doc']['task_outcomes'],
            'ui_gap_audit': res['summary_doc']['ui_gap_audit'],
            'backlog_counts': res['summary_doc']['backlog_counts'],
            'integrity_checks': res['walkthrough_doc']['integrity_checks'],
        }
        print(json.dumps(brief, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == '__main__':
    sys.exit(main())
