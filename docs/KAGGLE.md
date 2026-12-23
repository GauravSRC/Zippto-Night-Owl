# Run the two notebooks

Use [01 Foundation](../notebooks/01_foundation.ipynb) for cleaning, the operating bridge, twelve SQL answers and its small chart export. [02 Experiment and forecast](../notebooks/02_experiment_forecast.ipynb) independently rebuilds those inputs and adds the complete Phase 2 analysis. Both execute the shared package on CPU. No API keys are required.

## Evidence and reproducibility

The supplied executed notebook was pinned to 12eb24c. Nine code cells ran in sequence under Python 3.13.18 with no error outputs, a successful 12-answer replay and a 3,332,123-byte Phase 2 ZIP. The host printed dependency-conflict warnings. This establishes that run only. The release 21 template adds a pooled model comparison, finance, subgroup and recorded routing evidence. Its local CPU checks are separate from execution on Kaggle.

Notebook 02 prints the interpreter and imported module paths and versions. Use a fresh kernel, a private input directory and the SHA-specific package target. If an already-imported host package is selected unexpectedly, restart and inspect the paths before comparing results. Leave unrelated Kaggle packages alone. The CLI alternative at the same detached revision is `python -m pip install -e ".[analysis,notebook]"` in a fresh Python 3.12 environment followed by `python -m zippto_night_owl phase2 --data-dir <extracted-folder> --output-dir artifacts`.

## Local

Install `requirements-dev.txt` as in the [README](../README.md). In VS Code choose the checkout's .venv kernel from the project or notebooks directory. Keep CODE_REF blank and optionally set DATA_DIR to the extracted folder. Restart and Run All. Both use `artifacts/`, so run 02 last to leave the complete dashboard available. Local exports are `artifacts/zippto_review.zip` and `artifacts/zippto_phase2_review.zip`.

## Kaggle with Internet

1. Import the current 02 template from the final revision. Attach all nine supplied v1.1 files together, including README.md and questions.md. Keep the notebook and its working files private. Use a CPU session with Python 3.12 or 3.13 and enable Internet for Git and pip.
2. Set CODE_REF in the first code cell to the full 40-character final release SHA from the handoff response. To recover it, run `git log --format="%H %s" --reverse main` and locate **docs: publish evaluation and decision evidence** at slot 21. Confirm that the final workflow succeeded for that revision. Leave the other settings empty unless choosing between several datasets or working offline.
3. Start a fresh kernel and use Save & Run All. Check the printed detached SHA. There is no branch fallback. Dependencies install under `/kaggle/working/zippto_packages` using only the analysis and notebook extras. This avoids changing the host's Starlette installation. The package is read from the verified checkout in `/kaggle/working/zippto_source`.
4. Discovery searches recursively under `/kaggle/input` for orders.csv with all required siblings. If multiple complete directories are listed, set DATA_DIR to the full path of one and restart. Never write into an input directory.
5. Confirm the 12-answer replay and review the input hashes, effects, holdout dates and ZIP listing. Download `/kaggle/working/zippto_outputs/zippto_phase2_review.zip`. Extract it together so the HTML files find the shared Plotly script. Inspect inventory.json for file hashes, omissions and hosting status. The two review tables contain identifier-free assigned-user outcomes and daily city demand. Share only the intended review materials.

The downloaded Phase 1 run included a final interactive `input("Enter folder path:")` cell. Remove that cell if reusing the saved copy. The templates list prepared tables and reports through OUTPUT and REPORTS without a prompt. The earlier downloaded ZIP contained eleven reports and two charts. The 24 listed Parquets were separate working files. Build the dashboard snapshot with the CLI from a complete Phase 2 run.

## Offline source and wheels

Prepare a Git bundle from a checkout where main contains the selected revision.

```powershell
git bundle create zippto-source.bundle main
git bundle verify zippto-source.bundle
```

On a connected Linux machine matching the Kaggle platform and Python version, check out the same SHA and collect compatible dependencies and build tools.

```text
python -m pip wheel --wheel-dir wheels ".[analysis,notebook]" "setuptools>=69" wheel
```

Attach both as private inputs. Set SOURCE_BUNDLE and WHEELS to the full paths of the bundle file and wheels folder. Keep CODE_REF pinned. Git fetches the bundled main reference and verifies the requested detached revision. Pip uses the local wheel directory with index access disabled. Use a clean kernel to avoid conflicts with previously loaded binary libraries.

Local validation covers fresh-kernel execution and input selection. Authenticated Kaggle execution of these templates remains a manual check.
