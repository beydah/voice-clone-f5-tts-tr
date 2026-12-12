# Private workspace backups

Use scripts/private_backup.py with an explicit --root. Plan is read-only and reports counts, never record contents. The selected scope covers Brain, Archive except encrypted-backups, private role memory and skill outputs/state, product .env files and documented local-only evidence. Git stores, dependency trees, build caches, retained generated install attempts and clean-checkout clones are excluded. Do not assume a filename exclusion protects an unknown secret elsewhere: inspect the aggregate scope and user ownership first.

Use official age binaries with their release digest verified. Keep the identity outside the workspace and outside every archive; restrict its ACL. Keep a separate offline identity copy under the account owner's control. A same-disk encrypted archive does not protect against loss of the disk.

Commands (all archive/output paths explicit):

- `python scripts/private_backup.py plan --root TARGET`
- `python scripts/private_backup.py backup --root TARGET --recipient PUBLIC_RECIPIENT --archive TARGET/04_Archive/encrypted-backups/NAME.tar.gz.age --age AGE_BINARY`
- `python scripts/private_backup.py verify --archive ARCHIVE --identity IDENTITY_FILE --age AGE_BINARY`
- `python scripts/private_backup.py restore --archive ARCHIVE --identity IDENTITY_FILE --destination NEW_DIRECTORY --age AGE_BINARY`

The helper streams gzip/tar directly into age, embeds the SHA-256 manifest in ciphertext, and authenticates the complete age stream before publishing a restored directory. Verify decrypts and hashes without writing restored plaintext. Windows publication uses non-overwriting rename, supporting NTFS and FAT32. POSIX publication uses a same-filesystem hard link. Output creation never overwrites an existing archive. FAT32 cannot hold a single file of 4 GiB or larger; use NTFS/exFAT or a separate disk for larger archives. Restore accepts only unique regular files with portable non-traversing names, rejects symlinks/hard links, limits count/size, uses a temporary staging directory, and requires a new destination. Leave production sources untouched during verification. Test wrong keys, tampering, existing outputs, scope exclusions and real synthetic roundtrip before a real backup.
