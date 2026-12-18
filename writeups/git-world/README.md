# Git World — Shaastra CTF Writeup

**Category:** Git / Forensics

## Step 1 — Inspect the challenge files

I started by listing the supplied files and checking their types. The folder contained a normal-looking `msg.txt` file and a hidden `.git` directory.

```bash
ls -la
file msg.txt
cat msg.txt
```

The message itself did not reveal the complete flag. Since the `.git` directory was included, I decided to inspect the repository history rather than only looking at the current file.

## Step 2 — Inspect the commit history and branches

I checked the commits and all available branches:

```bash
git log --all --oneline --decorate --graph
git branch -a
```

The repository contained a `master` branch with ten commits and an additional `side` branch. This suggested that some information might have been removed from the latest version or placed on another branch.

## Step 3 — Recover the first part from an older commit

I inspected the changes to `msg.txt` across all commits:

```bash
git log --all -p -- msg.txt
```

The seventh commit, `9033644` (`seventh commit`), added this line:

```text
Here is the flag for you: Shaastra{m@
```

The following commit removed that line. This showed why checking only the latest version of `msg.txt` was not enough.

The first part recovered was:

```text
Shaastra{m@
```

## Step 4 — Find the second part in commit metadata

The fifth commit's message hinted that another part could be found in a commit. I inspected the metadata of the fourth commit:

```bash
git show -s --format=fuller 5f1fc36
```

Its author name was:

```text
ster_!n
```

This provided the middle part of the flag.

## Step 5 — Inspect the side branch

Next, I checked the file stored on the additional branch:

```bash
git show side:flag.txt
```

It contained:

```text
And here is the last part: _g1t_commit}
```

This gave the final part:

```text
_g1t_commit}
```

## Step 6 — Combine and verify the flag

Combining the three recovered pieces in order:

- First part: `Shaastra{m@`
- Middle part: `ster_!n`
- Final part: `_g1t_commit}`

The complete flag is:

```text
Shaastra{m@ster_!n_g1t_commit}
```

## Conclusion

The flag was split across different parts of the Git repository. The first part had been removed from a later version of `msg.txt`, the middle part was hidden in a commit author's name, and the final part was stored in `flag.txt` on the `side` branch. Inspecting the commit history, commit metadata and all branches revealed the complete flag.

**Flag:** `Shaastra{m@ster_!n_g1t_commit}`
