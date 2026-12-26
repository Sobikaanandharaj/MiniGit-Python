import os
import json
import sys


REPO = ".minigit"
COMMITS = ".minigit/commits"
STAGING = ".minigit/staging.json"
DELETED = ".minigit/deleted.json"
BRANCHES = ".minigit/branches.json"
HEAD = ".minigit/HEAD"


def load_json(path, default):
    if not os.path.exists(path):
        return default

    with open(path, "r") as file:
        return json.load(file)


def save_json(path, data):
    with open(path, "w") as file:
        json.dump(data, file, indent=4)


def current_branch():
    if not os.path.exists(HEAD):
        return None

    with open(HEAD, "r") as file:
        return file.read().strip()


def get_commit_files(branch_name, up_to_id=None):
    snapshot = {}

    if not os.path.exists(COMMITS):
        return snapshot

    commit_names = [
        name for name in os.listdir(COMMITS)
        if name.endswith(".json")
        and name[:-5].isdigit()
    ]

    commit_names.sort(key=lambda name: int(name[:-5]))

    for name in commit_names:
        commit_id = name[:-5]

        if up_to_id is not None:
            if int(commit_id) > int(up_to_id):
                continue

        path = os.path.join(COMMITS, name)

        with open(path, "r") as file:
            data = json.load(file)

        if data.get("branch") != branch_name:
            continue

        snapshot.update(data.get("files", {}))

        for filename in data.get("deleted", []):
            snapshot.pop(filename, None)

    return snapshot


def restore_snapshot(snapshot, previous_snapshot=None):
    if previous_snapshot is None:
        previous_snapshot = {}

    for filename in previous_snapshot:
        if filename not in snapshot and os.path.isfile(filename):
            os.remove(filename)

    for filename, content in snapshot.items():
        folder = os.path.dirname(filename)

        if folder:
            os.makedirs(folder, exist_ok=True)

        with open(filename, "w") as file:
            file.write(content)


def init():
    os.makedirs(COMMITS, exist_ok=True)

    if not os.path.exists(STAGING):
        save_json(STAGING, [])

    if not os.path.exists(DELETED):
        save_json(DELETED, [])

    if not os.path.exists(BRANCHES):
        save_json(BRANCHES, {"main": "0"})

    if not os.path.exists(HEAD):
        with open(HEAD, "w") as file:
            file.write("main")

    print("MiniGit repository initialized successfully!")
    print("Repository structure is ready!")


def add(filename):
    if not os.path.isfile(filename):
        print("Error: File does not exist!")
        return

    staged_files = load_json(STAGING, [])
    deleted_files = load_json(DELETED, [])

    if filename in deleted_files:
        deleted_files.remove(filename)

    if filename not in staged_files:
        staged_files.append(filename)
        print(f"File '{filename}' added successfully!")
    else:
        print("File is already staged!")

    save_json(STAGING, staged_files)
    save_json(DELETED, deleted_files)

    print("Staging area updated!")


def commit(message):
    if not os.path.exists(REPO):
        print("Not a MiniGit repository!")
        return

    staged_files = load_json(STAGING, [])
    deleted_files = load_json(DELETED, [])

    if not staged_files and not deleted_files:
        print("Nothing to commit!")
        return

    branch_name = current_branch()
    branches = load_json(BRANCHES, {})

    if not branch_name or branch_name not in branches:
        print("Branch information not found!")
        return

    snapshot = get_commit_files(branch_name)

    for filename in staged_files:
        if not os.path.isfile(filename):
            print(f"Error: File '{filename}' not found!")
            return

        with open(filename, "r") as file:
            snapshot[filename] = file.read()

    for filename in deleted_files:
        snapshot.pop(filename, None)

    commit_numbers = [
        int(name[:-5])
        for name in os.listdir(COMMITS)
        if name.endswith(".json") and name[:-5].isdigit()
    ]

    commit_id = str(max(commit_numbers, default=0) + 1)

    commit_data = {
        "id": commit_id,
        "message": message,
        "branch": branch_name,
        "files": snapshot,
        "deleted": deleted_files
    }

    commit_path = os.path.join(COMMITS, commit_id + ".json")
    save_json(commit_path, commit_data)

    branches[branch_name] = commit_id
    save_json(BRANCHES, branches)

    save_json(STAGING, [])
    save_json(DELETED, [])

    print(f"Commit {commit_id} created successfully!")


def status():
    if not os.path.exists(REPO):
        print("Not a MiniGit repository!")
        return

    staged_files = load_json(STAGING, [])
    deleted_files = load_json(DELETED, [])

    branch_name = current_branch()

    if not branch_name:
        print("HEAD information not found!")
        return

    committed_files = get_commit_files(branch_name)

    all_files = []

    for root, dirs, files in os.walk("."):
        dirs[:] = [
            directory for directory in dirs
            if directory not in {".minigit", "__pycache__", ".git"}
        ]

        for filename in files:
            path = os.path.join(root, filename)
            all_files.append(
                os.path.relpath(path, ".").replace("\\", "/")
            )

    untracked = []
    modified = []
    committed = []
    unstaged_deleted = []

    for filename in all_files:
        if filename in staged_files:
            continue

        if filename in deleted_files:
            continue

        if filename not in committed_files:
            untracked.append(filename)
        else:
            with open(filename, "r") as file:
                content = file.read()

            if content == committed_files[filename]:
                committed.append(filename)
            else:
                modified.append(filename)

    for filename in committed_files:
        if filename not in all_files and filename not in deleted_files:
            unstaged_deleted.append(filename)

    print("\nMiniGit Status")
    print("Current branch:", branch_name)

    print("\nStaged files:")
    print("\n".join(staged_files) if staged_files else "None")

    print("\nStaged deletions:")
    print("\n".join(deleted_files) if deleted_files else "None")

    print("\nUntracked files:")
    print("\n".join(untracked) if untracked else "None")

    print("\nModified files:")
    print("\n".join(modified) if modified else "None")

    print("\nDeleted but not staged:")
    print("\n".join(unstaged_deleted) if unstaged_deleted else "None")

    print("\nCommitted files:")
    print("\n".join(committed) if committed else "None")


def log():
    if not os.path.exists(COMMITS):
        print("No commits found!")
        return

    commit_names = [
        name for name in os.listdir(COMMITS)
        if name.endswith(".json") and name[:-5].isdigit()
    ]

    commit_names.sort(
        key=lambda name: int(name[:-5]),
        reverse=True
    )

    if not commit_names:
        print("No commits found!")
        return

    print("\nMiniGit Commit History")

    for name in commit_names:
        path = os.path.join(COMMITS, name)

        with open(path, "r") as file:
            data = json.load(file)

        print("\n-------------------------")
        print("Commit ID:", data["id"])
        print("Message:", data["message"])
        print("Branch:", data.get("branch", "Unknown"))
        print("Files:", ", ".join(data.get("files", {}).keys()))
        print("Deleted:", ", ".join(data.get("deleted", [])) or "None")


def checkout(commit_id):
    commit_path = os.path.join(COMMITS, commit_id + ".json")

    if not os.path.exists(commit_path):
        print("Commit not found!")
        return

    with open(commit_path, "r") as file:
        data = json.load(file)

    branch_name = data.get("branch")

    snapshot = get_commit_files(branch_name, commit_id)

    previous_snapshot = get_commit_files(current_branch())

    restore_snapshot(snapshot, previous_snapshot)

    save_json(STAGING, [])
    save_json(DELETED, [])

    print(f"Checked out commit {commit_id} successfully!")
    print("Note: Branch pointer remains unchanged.")


def diff(filename):
    if not os.path.isfile(filename):
        print("File does not exist!")
        return

    branch_name = current_branch()

    if not branch_name:
        print("Branch information not found!")
        return

    committed_files = get_commit_files(branch_name)

    if filename not in committed_files:
        print("File not found in commits!")
        return

    with open(filename, "r") as file:
        current_content = file.read()

    old_content = committed_files[filename]

    if current_content == old_content:
        print("No changes detected!")
    else:
        print("\nChanges detected!")
        print("\nCommitted version:")
        print(old_content)
        print("\nCurrent version:")
        print(current_content)


def reset(filename):
    staged_files = load_json(STAGING, [])

    if filename not in staged_files:
        print("File is not staged!")
        return

    staged_files.remove(filename)
    save_json(STAGING, staged_files)

    print(f"File '{filename}' removed from staging!")


def branch(name):
    if not os.path.exists(REPO):
        print("Not a MiniGit repository!")
        return

    branches = load_json(BRANCHES, {})

    if name in branches:
        print("Branch already exists!")
        return

    active = current_branch()

    if not active or active not in branches:
        print("Current branch not found!")
        return

    branches[name] = branches[active]
    save_json(BRANCHES, branches)

    print(f"Branch '{name}' created successfully!")


# =====================================
# 10. SWITCH
# =====================================

def switch_branch(name):
    branches = load_json(BRANCHES, {})

    if name not in branches:
        print("Branch does not exist!")
        return

    if name == current_branch():
        print("Already on this branch!")
        return

    if load_json(STAGING, []) or load_json(DELETED, []):
        print("Commit or reset staged changes first!")
        return

    old_branch = current_branch()

    old_snapshot = get_commit_files(old_branch)
    new_snapshot = get_commit_files(name)

    restore_snapshot(new_snapshot, old_snapshot)

    with open(HEAD, "w") as file:
        file.write(name)

    print(f"Switched to branch '{name}' successfully!")


# =====================================
# 11. MERGE
# =====================================

def merge(branch_name):
    branches = load_json(BRANCHES, {})

    if branch_name not in branches:
        print("Branch does not exist!")
        return

    target_branch = current_branch()

    if branch_name == target_branch:
        print("Cannot merge a branch into itself!")
        return

    if load_json(STAGING, []) or load_json(DELETED, []):
        print("Commit or reset staged changes first!")
        return

    source_snapshot = get_commit_files(branch_name)
    target_snapshot = get_commit_files(target_branch)

    if branches[branch_name] == "0":
        print("Source branch has no commits!")
        return

    merged_snapshot = target_snapshot.copy()
    merged_snapshot.update(source_snapshot)

    previous_snapshot = target_snapshot.copy()

    restore_snapshot(merged_snapshot, previous_snapshot)

    commit_numbers = [
        int(name[:-5])
        for name in os.listdir(COMMITS)
        if name.endswith(".json") and name[:-5].isdigit()
    ]

    commit_id = str(max(commit_numbers, default=0) + 1)

    merge_data = {
        "id": commit_id,
        "message": f"Merged branch '{branch_name}' into '{target_branch}'",
        "branch": target_branch,
        "files": merged_snapshot,
        "deleted": []
    }

    save_json(
        os.path.join(COMMITS, commit_id + ".json"),
        merge_data
    )

    branches[target_branch] = commit_id
    save_json(BRANCHES, branches)

    print(f"Branch '{branch_name}' merged successfully!")


# =====================================
# 12. RM
# =====================================

def rm(filename):
    if not os.path.isfile(filename):
        print("Error: File does not exist!")
        return

    staged_files = load_json(STAGING, [])
    deleted_files = load_json(DELETED, [])

    branch_name = current_branch()

    committed_files = get_commit_files(branch_name)

    is_tracked = filename in committed_files

    if filename in staged_files:
        staged_files.remove(filename)

    os.remove(filename)

    if is_tracked and filename not in deleted_files:
        deleted_files.append(filename)

    save_json(STAGING, staged_files)
    save_json(DELETED, deleted_files)

    if is_tracked:
        print(f"File '{filename}' removed and staged for deletion!")
    else:
        print(f"Untracked file '{filename}' removed!")


# =====================================
# COMMAND HANDLER
# =====================================

if len(sys.argv) > 1:

    command = sys.argv[1]

    if command == "init":
        init()

    elif command == "add" and len(sys.argv) > 2:
        add(sys.argv[2])

    elif command == "commit" and len(sys.argv) > 2:
        commit(" ".join(sys.argv[2:]))

    elif command == "status":
        status()

    elif command == "log":
        log()

    elif command == "checkout" and len(sys.argv) > 2:
        checkout(sys.argv[2])

    elif command == "diff" and len(sys.argv) > 2:
        diff(sys.argv[2])

    elif command == "reset" and len(sys.argv) > 2:
        reset(sys.argv[2])

    elif command == "branch" and len(sys.argv) > 2:
        branch(sys.argv[2])

    elif command == "switch" and len(sys.argv) > 2:
        switch_branch(sys.argv[2])

    elif command == "merge" and len(sys.argv) > 2:
        merge(sys.argv[2])

    elif command == "rm" and len(sys.argv) > 2:
        rm(sys.argv[2])

    else:
        print("Unknown command or missing filename!")

else:
    print("Please enter a MiniGit command!")
