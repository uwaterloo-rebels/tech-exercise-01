OpenDev runs Gerrit 3.13, which removed robot comments (release notes: https://www.gerritcodereview.com/3.13.html, "Removal of robot comments"). The `/robotcomments` endpoint returns 404 "robot comments unsupported" for every change, so the resource is not available on this server. The decision is to drop robot comments from the collection entirely. Bot detection will rely on the `SERVICE_USER` tag (already requested with `DETAILED_ACCOUNTS`) and the rules in `data/bot_rules.yaml`.

Apply the following changes:

1. In `src/collect.py`: remove the robot comments fetch. Each change now requires exactly two resources: detail and inline comments. Remove any reference to the `robotcomments/` directory. Update the module docstring accordingly.

2. In `src/gerrit.py`: remove the `get_robot_comments` method. Keep everything else unchanged.

3. In `tests/test_collect.py` and `tests/test_gerrit.py`: remove or update any test that references robot comments. All remaining tests must pass.

4. If `setup_structure.ps1` creates `data/raw/robotcomments/`, remove that line.

5. Do not touch `data/raw/changes/` or `data/raw/comments/` (the 20 files from the sample run are valid and must be kept). Do not delete `data/raw/robotcomments/` either; I will remove it by hand.

6. Run the full test suite and then re-run `python src\collect.py --limit 20`. The expected output is `DONE total=20 collected=20 failed=0` (the 40 existing files are skipped, zero network calls). Show me both outputs.

Do not modify any file under `.engineering/`. The architecture documents will be updated separately.
Show less
Bash