# Run the foundation notebook

## Local

Install `requirements-dev.txt` as in the [README](../README.md). Open [01_foundation.ipynb](../notebooks/01_foundation.ipynb) in VS Code using the checkout's .venv kernel. Start from the checkout or its notebooks folder. Keep CODE_REF blank. Leave DATA_DIR unset for local discovery or provide an absolute directory. Restart the kernel and Run All. The shared run function rebuilds artifacts. The final cell writes `artifacts/zippto_review.zip`.

## Kaggle with Internet

1. Import the notebook into Kaggle. Attach all nine original files together under `/kaggle/input`. Input is read-only. Select a CPU session with Python 3.11 or 3.12 and enable Internet for Git and pip. A GPU session also runs this CPU workload.
2. Paste the full 40-character fifth commit SHA from the Phase 1 handoff response into CODE_REF in the first code cell. The notebook cannot embed its own containing commit ID. Never use a moving branch. To recover that SHA from this repository's linear history, use `git log --format="%H %s" --reverse main` and find the notebook and dashboard foundation commit.
3. Restart the kernel and Run All. The notebook fetches that revision into `/kaggle/working/zippto_source`, checks out detached HEAD, verifies and prints the SHA, and installs the declared package dependencies with the kernel's Python interpreter.
4. Input discovery searches recursively for orders.csv with every required sibling. If it lists several complete candidates, set DATA_DIR to one exact path and rerun. If none qualify, attach the full extracted dataset including README.md and questions.md.
5. Confirm the verification cell reports unchanged inputs and 12 reproduced answers. Download `/kaggle/working/zippto_outputs/zippto_review.zip`. It contains 11 review files and two self-contained HTML charts. Keep the rest of the working directory private because it contains record-level tables.

## Offline source and wheels

On a machine with the verified final commit reachable from main, create an uploadable Git bundle. This includes the tracked history and omits the extracted dataset and other untracked files.

```powershell
git bundle create zippto-source.bundle main
git bundle verify zippto-source.bundle
```

Attach this file as a private Kaggle input. Set SOURCE_BUNDLE to its full file path under `/kaggle/input`. Keep the same immutable CODE_REF. The notebook fetches the bundled main reference, then explicitly checks out and verifies the requested commit.

With compatible pinned dependencies and setuptools already installed, leave WHEELS empty for offline installation without build isolation. Otherwise prepare the wheel directory on an Internet-connected Linux environment matching Kaggle's Python, architecture and platform. From the checkout run

```text
python -m pip download --only-binary=:all: --dest wheels -r requirements.txt "setuptools>=69" wheel
```

Attach the wheel directory as another input and set WHEELS to its path. The notebook supplies pip with `--no-index --find-links`. Windows binary wheels are incompatible with Kaggle's Linux kernel. If a library was already loaded at a conflicting version, restart a clean session with compatible versions.

Local checks exercised notebook syntax, fresh-kernel execution, nested discovery, multiple-source rejection and Git checkout over HTTPS and a bundle. Authenticated Kaggle UI execution remains a manual check.
