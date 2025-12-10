#!/usr/bin/env python
import os
import sys
from erp_saas.manage import main

def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "erp_saas.config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
