#!/usr/bin/env python3
""" Script to find and manage empty directories after file sorting operations: """

import os
import sys
import shutil
from pathlib import Path

def find_empty_dirs(root_path, ignore_names=None):
    """Find all empty directories recursively."""
    if ignore_names is None:
        ignore_names = ['.DS_Store', '.git', '.gitkeep', '.empty']

    empty_dirs = []

    for dirpath, dirnames, filenames in os.walk(root_path, topdown=False):
        # Filter out ignored files
        filtered_files = [f for f in filenames if f not in ignore_names]

        dir_full_path = Path(dirpath)

        # Check if directory is effectively empty
        is_empty = len(filtered_files) == 0 and len(dirnames) == 0

        # Also check if it contains only ignored files
        if len(filtered_files) == 0:
            # Check subdirectories - are they all empty?
            all_subdirs_empty = True
            for subdir in dirnames:
                subdir_path = os.path.join(dirpath, subdir)
                if subdir_path not in empty_dirs:
                    all_subdirs_empty = False
                    break

            if all_subdirs_empty:
                empty_dirs.append(dir_full_path)

    return empty_dirs


def main():
    # Configuration
    current_dir = Path.cwd()
    cleanup_dir_name = "cleanup_unwanted_dir"
    cleanup_path = current_dir / cleanup_dir_name

    print("=" * 60)
    print("EMPTY DIRECTORY CLEANUP TOOL")
    print("=" * 60)
    print(f"Searching in: {current_dir}")
    print()

    # Find empty directories
    print("Scanning for empty directories...")
    empty_dirs = find_empty_dirs(current_dir)

    if not empty_dirs:
        print("No empty directories found!")
        sys.exit(0)

    # Report findings
    print(f"\nFound {len(empty_dirs)} empty directories:")
    print("-" * 40)
    for i, dir_path in enumerate(empty_dirs, 1):
        print(f"{i:3}. {dir_path.relative_to(current_dir)}")

    # Ask about cleanup directory creation
    print("\n" + "=" * 40)
    response = input(f"\nCreate '{cleanup_dir_name}' and move empty dirs there? (y/N): ").strip().lower()

    if response not in ['y', 'yes']:
        print("\nEmpty directories (relative paths):")
        for dir_path in empty_dirs:
            print(f"  {dir_path.relative_to(current_dir)}")
        print("\nExiting without changes.")
        sys.exit(0)

    # Create cleanup directory
    try:
        cleanup_path.mkdir(exist_ok=True)
        print(f"\nCreated: {cleanup_path}")
    except Exception as e:
        print(f"Error creating cleanup directory: {e}")
        sys.exit(1)

    # Move empty directories
    moved_count = 0
    failed_moves = []

    print("\nMoving empty directories...")
    for dir_path in empty_dirs:
        try:
            # Create equivalent path in cleanup directory
            relative_path = dir_path.relative_to(current_dir)
            target_path = cleanup_path / relative_path

            # Create parent directories if needed
            target_path.parent.mkdir(parents=True, exist_ok=True)

            # Move the directory
            shutil.move(str(dir_path), str(target_path))
            print(f"  ✓ Moved: {relative_path}")
            moved_count += 1

        except Exception as e:
            print(f"  ✗ Failed to move {dir_path}: {e}")
            failed_moves.append((dir_path, str(e)))

    print(f"\nSuccessfully moved: {moved_count}/{len(empty_dirs)} directories")

    if failed_moves:
        print("\nFailed moves:")
        for path, error in failed_moves:
            print(f"  {path}: {error}")

    # Ask about deletion
    print("\n" + "=" * 40)
    if moved_count == 0:
        print("No directories were moved. Nothing to delete.")
        sys.exit(0)

    # Show what's in cleanup directory
    print(f"\nContents of '{cleanup_dir_name}':")
    print("-" * 40)

    cleanup_items = list(cleanup_path.rglob("*"))
    dirs_in_cleanup = [p for p in cleanup_items if p.is_dir()]

    for item in sorted(cleanup_items):
        rel_path = item.relative_to(cleanup_path)
        if item.is_dir():
            print(f"  📁 {rel_path}/")
        else:
            print(f"  📄 {rel_path}")

    # Delete confirmation
    response = input(f"\nDelete '{cleanup_dir_name}' and all its contents? (y/N): ").strip().lower()

    if response not in ['y', 'yes']:
        print(f"\nCleanup directory preserved at: {cleanup_path}")
        print(f"Total items in cleanup: {len(cleanup_items)}")
        sys.exit(0)

    # Final confirmation for deletion
    confirm = input(
        f"\nARE YOU SURE? This will PERMANENTLY DELETE {len(cleanup_items)} items. (type 'DELETE' to confirm): ").strip()

    if confirm != "DELETE":
        print("\nDeletion cancelled.")
        print(f"Cleanup directory preserved at: {cleanup_path}")
        sys.exit(0)

    # Perform deletion
    try:
        print(f"\nDeleting {cleanup_path}...")
        shutil.rmtree(cleanup_path)
        print("✓ Successfully deleted cleanup directory and all contents.")
    except Exception as e:
        print(f"✗ Error during deletion: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()