Read the folder tree declared in section "2.4 Internal structure" of .engineering/architecture/02-application-architecture.md, and the data layout in section "3.3 File layout" of .engineering/architecture/03-data-architecture.md. Those two sections are the single source of truth for the repository structure.

Generate a PowerShell script named setup_structure.ps1 at the repository root that creates that structure. 

The requirements are the following:
1. Create every directory shown in the tree, including the data/raw subdirectories    (changes, comments, robotcomments) and data/processed/stats. Use New-Item -ItemType Directory -Force so the script is idempotent.
2. Place an empty .gitkeep in every directory that would otherwise be empty and is tracked by Git (tests/fixtures, data/processed/stats, figures, report/cases, report/generated, ai-sessions). Do not add .gitkeep under data/raw, which is   git-ignored.
3. Create empty src/__init__.py and tests/__init__.py if they do not exist.
4. Do not create or overwrite any other file: no run.py, README.md, requirements.txt, .gitignore, YAML rule files, parquet or figure files. The script only guarantees that directories and placeholder files exist. Never overwrite an existing file.
5. Honour the environment variable DATA_RAW_DIR: when it is set, create the raw subdirectories under that path instead of data/raw, and print which path was used.
6. Support -WhatIf (SupportsShouldProcess) so I can preview the actions, and print a short summary at the end: directories created, directories already present, placeholder files created.
7. Write the file as UTF-8 without BOM, with LF line endings, and keep it compatible with Windows PowerShell 5.1 and PowerShell 7.

Do not modify the architecture documents. If the tree in 2.4 and the layout in 3.3 disagree on any path, stop and list the differences instead of guessing. When done, show me the command to run it and the command to preview it with -WhatIf.