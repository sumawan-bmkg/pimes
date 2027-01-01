# COLLECTOR DISCOVERY

## bmkg_sftp.yaml

- Type: SFTP
- Status: fail_port22
- Host: 202.90.198.224
- Port: 22

## collector.yaml

- Type: SSH/SFTP
- Status: connected
- Host: 202.90.198.224
- Port: 4343

## ftp_collector.py

- Type: FTP
- Status: production_ftp
- Host: ftp.bmkg.go.id
- Port: 21

## sftp_collector.py

- Type: SFTP (stub)
- Status: stub_only
- Host: ?
- Port: ?

