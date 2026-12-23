#!/bin/bash
set -e

echo "[ROUTER ENTRYPOINT] Starting FRRouting container setup..."

# Ensure FRR config directories exist with proper permissions
mkdir -p /etc/frr /var/run/frr /var/log/frr
chown -R frr:frr /etc/frr /var/run/frr /var/log/frr 2>/dev/null || true
chmod -R 775 /etc/frr /var/run/frr /var/log/frr 2>/dev/null || true

# Generate SSH host keys if not present
if [ ! -f /etc/ssh/ssh_host_rsa_key ]; then
    echo "[ROUTER ENTRYPOINT] Generating SSH host keys..."
    ssh-keygen -A
fi

# Ensure admin user exists with password 'admin'
if ! id "admin" &>/dev/null; then
    echo "[ROUTER ENTRYPOINT] Creating user 'admin'..."
    useradd -m -s /bin/bash admin 2>/dev/null || adduser -D -s /bin/bash admin 2>/dev/null || true
fi

echo "admin:admin" | chpasswd
echo "root:admin" | chpasswd

# Grant admin user permissions for FRR and vtysh
addgroup admin frrvty 2>/dev/null || true
addgroup admin frr 2>/dev/null || true
addgroup admin wheel 2>/dev/null || true
usermod -aG frr,frrvty,wheel admin 2>/dev/null || true
mkdir -p /etc/sudoers.d
echo 'admin ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/admin
touch /etc/frr/vtysh.conf
chown -R frr:frrvty /etc/frr
chmod 4755 /usr/bin/vtysh 2>/dev/null || true

# Configure SSH daemon
mkdir -p /var/run/sshd
sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config 2>/dev/null || true
sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config 2>/dev/null || true
sed -i 's/PasswordAuthentication no/PasswordAuthentication yes/' /etc/ssh/sshd_config 2>/dev/null || true

# Copy configs if mounted or present
if [ -f /etc/frr/custom/frr.conf ]; then
    cp /etc/frr/custom/frr.conf /etc/frr/frr.conf
    chown frr:frr /etc/frr/frr.conf
    chmod 640 /etc/frr/frr.conf
fi

if [ -f /etc/frr/custom/daemons ]; then
    cp /etc/frr/custom/daemons /etc/frr/daemons
    chown frr:frr /etc/frr/daemons
    chmod 640 /etc/frr/daemons
fi

# Clean up any stale pid files or lockfiles from previous runs
rm -rf /var/run/frr/*.pid /var/tmp/frr/* 2>/dev/null || true

# Start FRRouting init service / daemons
echo "[ROUTER ENTRYPOINT] Starting FRR daemons..."
if [ -x /usr/lib/frr/frrinit.sh ]; then
    /usr/lib/frr/frrinit.sh start || echo "[WARN] frrinit.sh start warning"
elif [ -x /etc/init.d/frr ]; then
    /etc/init.d/frr start || echo "[WARN] /etc/init.d/frr start warning"
fi

echo "[ROUTER ENTRYPOINT] FRRouting Router initialized successfully."
echo "[ROUTER ENTRYPOINT] Starting OpenSSH server in foreground..."
exec /usr/sbin/sshd -D -e

