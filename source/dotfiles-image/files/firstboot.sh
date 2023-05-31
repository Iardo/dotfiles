#!/bin/bash
# Runs once, on the first boot of a machine installed from the dotfiles ISO.
# It needs the HOST and FINISH values that the kickstart wrote in the conf file, an empty HOST means it asks.

CONF=/etc/dotfiles-firstboot.conf
TREE=/usr/local/share/dotfiles/tree.tar.gz
DONE=/var/lib/dotfiles/firstboot-done
SUDOERS=/etc/sudoers.d/zz-dotfiles-firstboot

. "$CONF"
# The output already goes to the screen, /dev/console is added only when it is something else, like a serial line.
copies=(/var/log/dotfiles-firstboot.log)
case "$(awk '{ print $NF }' /sys/class/tty/console/active)" in
    tty0 | tty1) ;;
    *) copies+=(/dev/console) ;;
esac
exec > >(tee -a "${copies[@]}") 2>&1
echo "FIRSTBOOT start, kernel $(uname -r), host ${HOST:-to be chosen}"

user=$(awk -F: '$3 >= 1000 && $3 < 60000 { print $1; exit }' /etc/passwd)
if [ -z "$user" ]; then
    echo "FIRSTBOOT no user found, create one and run the bootstrap by hand"
    exit 1
fi
home=$(getent passwd "$user" | cut -d: -f6)

# The bootstrap uses sudo and nobody can type a password here, the permission is removed when this ends.
echo "$user ALL=(ALL) NOPASSWD:ALL" > "$SUDOERS"
trap 'rm -f "$SUDOERS"' EXIT
chmod 440 "$SUDOERS"

install -d -o "$user" -g "$user" "$home/dotfiles"
if ! tar -xzf "$TREE" -C "$home/dotfiles"; then
    echo "FIRSTBOOT could not unpack $TREE"
    exit 1
fi
chown -R "$user:$user" "$home/dotfiles"

as_user() { runuser -u "$user" -- env HOME="$home" PYTHONDONTWRITEBYTECODE=1 "$@"; }

# Only the Fedora hosts that are for a real machine are offered, the ones that start with @ are for tests.
choose_host() {
    local ids
    mapfile -t ids < <(as_user python3 "$home/dotfiles/source/dotfiles-install/main.py" list hosts | awk '$3 == "gnu" && $4 == "fedora" && $1 !~ /^@/ { print $1 }')
    if [ "${#ids[@]}" = 0 ]; then
        echo "FIRSTBOOT no host to offer, run the bootstrap by hand"
        exit 1
    fi
    if [ "${#ids[@]}" = 1 ]; then
        HOST=${ids[0]}
        return
    fi
    PS3="Host for this machine, type its number: "
    select HOST in "${ids[@]}"; do
        [ -n "$HOST" ] && break
    done
}

[ -n "$HOST" ] || choose_host
echo "FIRSTBOOT host $HOST"
as_user python3 "$home/dotfiles/source/dotfiles-install/bootstrap.py" --local "$home/dotfiles" --skip-path-check --host "$HOST" --yes
bootstrap=$?
as_user python3 "$home/dotfiles/source/dotfiles-install/main.py" plan
plan=$?
echo "RESULT bootstrap=$bootstrap plan=$plan"
# REPORT is set only for the test machine, which reads the result from its serial line.
[ -n "${REPORT:-}" ] && echo "RESULT bootstrap=$bootstrap plan=$plan" > "$REPORT"

install -d "$(dirname "$DONE")"
touch "$DONE"
if [ "$bootstrap" != 0 ] || [ "$plan" != 0 ]; then
    echo "FIRSTBOOT something differs, see /var/log/dotfiles-firstboot.log and run: python3 ~/dotfiles/source/dotfiles-install/main.py apply"
fi
sleep 2
case "$FINISH" in
    poweroff) systemctl poweroff ;;
    reboot) systemctl reboot ;;
esac
