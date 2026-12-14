# Selective local integration

scripts/snapshot.py materializes the pinned Git trees under ignored data/snapshots and checks every blob on reuse. This keeps the contributors' commits and their incompatible source layouts intact, avoids importing licensed blobs into a new branch history and makes the precise source for each calculation inspectable. Use the original remote to fetch the pinned commits. No remote changes or automatic conflict preferences were applied.
