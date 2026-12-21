"""The repository's history stays clean: no personal name or email, and one branch.

    python3 tools/check_history.py           # the whole history, the branches, and the identity of the next commit
    python3 tools/check_history.py --next    # only the identity of the next commit (the pre-commit hook runs this)

Every author and committer must use a no-reply address (a coding tool's own: noreply@anthropic.com or
noreply@openai.com, or a GitHub <id>+<name>@users.noreply.github.com address), so that nobody's personal email
is published with the code (AGENTS.md: Claude's identity, or your own tool's no-reply identity).
Work happens on main only: any other branch, here or on a remote, is reported. A branch whose every commit is already
on main holds no work (a cloud session's harness makes one of these on its own and cannot delete it): it is named, to be
deleted from a computer, and does not fail the check. Exit code 1 when anything is off.
"""
import subprocess, sys

TOOLS = ('noreply@anthropic.com', 'noreply@openai.com')      # coding tools' own no-reply identities
GITHUB = '@users.noreply.github.com'


def git(*args):
    """the output of a git command, or '' when it fails"""
    r = subprocess.run(['git', *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ''


def ok(email):
    """True for a no-reply address"""
    email = email.strip().lower()
    return email in TOOLS or email.endswith(GITHUB)


def next_identity():
    """problems with the identity the next commit would get"""
    bad = []
    for var in ('GIT_AUTHOR_IDENT', 'GIT_COMMITTER_IDENT'):
        ident = git('var', var)
        email = ident[ident.find('<') + 1:ident.find('>')] if '<' in ident else ''
        if not ok(email):
            bad.append(f'  the next commit would carry {var.split("_")[1].lower()} <{email or "none"}>: '
                       f'run  git config user.name Claude && git config user.email noreply@anthropic.com')
    return bad


def history():
    """problems in the commits of every branch, local and remote"""
    bad = []
    for line in git('log', '--all', '--format=%h%x09%ae%x09%ce').splitlines():
        h, a, c = line.split('\t')
        for role, email in (('author', a), ('committer', c)):
            if not ok(email):
                bad.append(f'  commit {h}: {role} has a personal address')
    return bad


def branches():
    """(problems, notes): the branches other than main that hold work of their own, and the ones that hold none"""
    refs = git('for-each-ref', '--format=%(refname)', 'refs/heads', 'refs/remotes').splitlines()
    mains = [r for r in refs if r == 'refs/heads/main' or (r.startswith('refs/remotes/') and r.split('/', 3)[3] == 'main')]
    bad, notes = [], []
    for r in refs:
        if r in mains or r.endswith('/HEAD'):
            continue
        name = r.split('/', 2)[2]
        own = git('rev-list', '--count', r, *(f'^{m}' for m in mains))
        if own == '0' and mains:
            notes.append(f'  branch {name}: empty (all of it is on main); delete it from a computer')
        else:
            bad.append(f'  branch {name}: {own or "?"} commit(s) that are not on main: work happens on main only')
    return bad, notes


def main():
    """run the checks and print what is off"""
    bad, notes = next_identity(), []
    if '--next' not in sys.argv:
        extra, notes = branches()
        bad += history() + extra
    if notes:
        print('leftover branches\n' + '\n'.join(notes))
    if bad:
        print('HISTORY CHECK\n' + '\n'.join(bad))
        return 1
    print('history check: clean' if '--next' not in sys.argv else 'identity check: clean')
    return 0


if __name__ == '__main__':
    sys.exit(main())
