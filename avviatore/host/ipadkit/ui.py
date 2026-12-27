# SPDX-License-Identifier: GPL-2.0-only
"""The installer's reports and questions, on the terminal, in Italian."""
import sys

_tty = sys.stdout.isatty()


def _c(code, s):
    return "\033[%sm%s\033[0m" % (code, s) if _tty else s


def title(n, total, text):
    print()
    print(_c("1", "Passo %d di %d: %s" % (n, total, text)))


def ok(text):
    print("  " + _c("32", "ok") + "    " + text)


def warn(text):
    print("  " + _c("33", "nota") + "  " + text)


def bad(text):
    print("  " + _c("31", "no") + "    " + text)


def info(text):
    for line in text.splitlines():
        print("        " + line)


def ask(question, default=False):
    """A yes/no question; DEFAULT when the answer is empty. Without a terminal: no."""
    if not sys.stdin.isatty():
        print("  %s [nessun terminale: no]" % question)
        return False
    suffix = " [S/n] " if default else " [s/N] "
    while True:
        a = input("  " + question + suffix).strip().lower()
        if not a:
            return default
        if a in ("s", "si", "sì", "y", "yes"):
            return True
        if a in ("n", "no"):
            return False


def ask_typed(question, expected):
    """True when the answer is EXPECTED, typed exactly. Without a terminal: False."""
    if not sys.stdin.isatty():
        print("  %s [nessun terminale: no]" % question)
        return False
    return input("  %s " % question).strip() == expected


def ask_number(question, low, high, step, default):
    """A whole number from LOW to HIGH in steps of STEP; DEFAULT when the answer is empty.
    Without a terminal: None."""
    if not sys.stdin.isatty():
        print("  %s [nessun terminale: nessuna risposta]" % question)
        return None
    while True:
        a = input("  %s [%d] " % (question, default)).strip()
        if not a:
            return default
        if a.isdigit() and low <= int(a) <= high and (int(a) - low) % step == 0:
            return int(a)
        print("  da %d a %d, a passi di %d" % (low, high, step))


def stop(text):
    print()
    print(_c("31", "Mi fermo: ") + text)
    sys.exit(1)
