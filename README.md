MiniGit – A Mini Version Control System

About

MiniGit is a beginner-friendly version control system developed using Python. It simulates basic Git operations and helps understand how version control works internally.

Features

- Initialize a repository
- Add files to staging
- Commit changes
- Check repository status
- View commit history
- Checkout previous commits
- Compare file changes
- Reset staged files
- Create branches
- Switch between branches
- Merge branches
- Remove tracked and untracked files

Technologies Used

- Python
- JSON
- File Handling
- OS Module

Project Structure

MiniGit/
├── mini_git.py
├── README.md
└── .minigit/
    ├── commits/
    ├── branches.json
    ├── HEAD
    ├── staging.json
    └── deleted.json

How to Run

1. Install Python.
2. Open the project folder in VS Code.
3. Open the terminal.
4. Run:

python mini_git.py init

Example commands:

python mini_git.py add hello.txt
python mini_git.py commit First commit
python mini_git.py status
python mini_git.py log

Learning Outcomes

- Understanding version control concepts
- Python file handling and JSON storage
- Working with branches and commits
- Building command-line applications

Note

MiniGit is an educational project. It implements simplified version-control operations and is not a replacement for Git.
