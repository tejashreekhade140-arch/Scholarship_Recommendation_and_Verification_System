import os
import sys
import traceback

from pathlib import Path
from datetime import datetime
from contextlib import redirect_stdout, redirect_stderr


BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = (
    Path(os.getenv('LOCALAPPDATA') or Path.home())
    / 'ScholarSpot'
    / 'logs'
)

LOG_FILE = LOG_DIR / 'deadline_reminders.log'


def main():

    os.chdir(BASE_DIR)

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # Limit log file growth
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > 1000000:

        LOG_FILE.replace(
            LOG_DIR / 'deadline_reminders.log.1'
        )

    with LOG_FILE.open(
        'a',
        encoding='utf-8',
        buffering=1
    ) as log:

        with redirect_stdout(log), redirect_stderr(log):

            print(
                f'\n[{datetime.now().isoformat()}] Reminder task started.'
            )

            try:

                from manage import main as django_main

                sys.argv = [
                    str(BASE_DIR / 'manage.py'),
                    'send_deadline_reminders',
                    *sys.argv[1:]
                ]

                django_main()

                print('Reminder task completed successfully.')

                return 0

            except SystemExit as error:

                print(f'Reminder task exit code: {error.code}')

                raise

            except Exception:

                traceback.print_exc()

                print('Reminder task failed.')

                return 1


if __name__ == '__main__':

    raise SystemExit(main())