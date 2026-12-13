# Backup and restore

The database volume is `nexora-db`. The filestore volume is `nexora-odoo` (attachments and the init marker). Both have to be restored together, or Odoo will miss files that the database still points at.

## Backup

With the stack running:

```bash
./scripts/backup.sh
```

This writes `backups/nexora-<utc stamp>.dump` (pg_dump custom format) and `backups/filestore-<utc stamp>.tar.gz`.

The dump is not encrypted. It contains the sample business data and hashed passwords.

## Restore

```bash
./scripts/restore.sh backups/nexora-STAMP.dump backups/filestore-STAMP.tar.gz
```

The script stops Odoo and the agent service, recreates the `nexora` database, restores the dump, replaces the filestore, and starts the services again. It overwrites the demo database.

## What this does not cover

Point-in-time recovery, off-site copies, encryption of the dump, and a tested restore on a second host. Those belong to the hosting decision that is still open. After a restore, sign in as a sample user and open a capital request to confirm the filestore and the database match.
