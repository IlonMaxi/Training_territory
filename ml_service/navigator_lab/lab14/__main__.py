import argparse
import json
import sys

from ..lab13.module import DEFAULT_CONFIG_PATH
from .audit import RESULTS_DIR, run_lab14_audit


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m navigator_lab.lab14')
    sub = parser.add_subparsers(dest='command', required=True)

    run_cmd = sub.add_parser('run')
    run_cmd.add_argument('--config', default=str(DEFAULT_CONFIG_PATH))
    run_cmd.add_argument('--output-dir', default=str(RESULTS_DIR))

    args = parser.parse_args(argv)
    if args.command == 'run':
        res = run_lab14_audit(output_dir=args.output_dir, config_path=args.config)
        brief = {
            'limitation_examples_path': res['limitation_examples_path'],
            'limitation_examples_sha16': res['limitation_examples_sha16'],
            'audit_summary_path': res['audit_summary_path'],
            'audit_summary_sha16': res['audit_summary_sha16'],
            'observed_cases_count': res['limitation_doc']['observed_cases_count'],
            'integrity_checks': res['limitation_doc']['integrity_checks'],
            'alpha_validation_diagnostic': {
                'macro_f1': res['summary_doc']['alpha_validation_diagnostic']['macro_f1'],
                'accuracy': res['summary_doc']['alpha_validation_diagnostic']['accuracy'],
                'other_wrong': res['summary_doc']['alpha_validation_diagnostic']['other_wrong'],
                'other_total': res['summary_doc']['alpha_validation_diagnostic']['other_total'],
                'top3_hits': res['summary_doc']['alpha_validation_diagnostic']['top3_hits'],
                'top3_total': res['summary_doc']['alpha_validation_diagnostic']['top3_total'],
                'zero_recall_classes': res['summary_doc']['alpha_validation_diagnostic']['zero_recall_classes'],
            },
        }
        print(json.dumps(brief, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == '__main__':
    sys.exit(main())
