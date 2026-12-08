Name:           xcp-ng-config
Version:        0
Release:        3%{?dist}

Summary:        XCP-ng configuration files
Group:          System Environment/Base
License:        GPL-2.0-or-later
URL:            https://github.com/xcp-ng-rpms/xcp-ng-config

Obsoletes:      xcp-ng-release < 8.99.0-0.8.ydi.17
# the presets of systemd, moved from xcp-ng-release-presets
Provides:       xs-presets = 1.4
Obsoletes:      xcp-ng-release-presets < 8.99.0-5
Requires(posttrans): systemd
# the configuration of the host, moved from xcp-ng-release-config, which xapi and xcp-ng-deps still require
Provides:       xcp-ng-release-config = 8.99.0-5
Obsoletes:      xcp-ng-release-config < 8.99.0-5
BuildRequires:  systemd-rpm-macros
Requires:       grep sed coreutils systemd logrotate
Requires(post): systemd
Requires(preun): systemd
Requires(postun): systemd
Requires(post): grep sed

Source0:        89-xcpng.preset
Source1:        99-default-disable.preset
# the presets of almalinux-release, which xcp-ng-release replaces
Source2:        90-default.preset
# the files of xcp-ng-release-config, branded, named after their directory when their own name is not unique
Source20:       dhclient.d-xs.sh
Source21:       logrotate.d-drbd
Source22:       logrotate.d-xcp-http-nbd-servers
Source23:       logrotate.d-xenserver
Source24:       blacklist-vfunc-drivers.conf
Source25:       bonding.conf
Source26:       mptbase.conf
Source27:       motd.xs
Source28:       history.sh
Source29:       xcp-ng-prompt.sh
Source30:       profile.d-xs.sh
Source31:       90-dom0.conf
Source32:       90-net.conf
Source33:       91-net-ipv6.conf
Source34:       chrony-wait.service.d-override.conf
Source35:       fcoe.service.d-local.conf
Source36:       lldpad.service.d-local.conf
Source37:       openvswitch.service.d-local.conf
Source38:       portreserve.service.d-local.conf
Source39:       vm.slice
Source40:       30-memory.rules
Source41:       56-block-scsi-generic.rules
Source42:       99-bridge.rules
Source43:       bfs-interfaces
Source44:       fcoe_driver
Source45:       iscsi-bfs-dhcp
Source46:       move-kernel-messages
Source47:       set-printk-console
Source48:       xen-cmdline
Source49:       curlrc
Source50:       wgetrc
Source51:       update-issue
Source52:       iscsi-bfs-dhcp.service
Source53:       move-kernel-messages.service
Source54:       syslog.target
Source55:       update-issue.service

%description
XCP-ng configuration files

%install
# Install the files with their modes in the archive of xcp-ng-release, like xcp-ng-release-config: %files makes the
# scripts executable. Executable in the build root, their shebangs would be changed, or refused, by brp-mangle-shebangs.
cd %{_sourcedir}
install -D -m 644 dhclient.d-xs.sh %{buildroot}%{_sysconfdir}/dhcp/dhclient.d/xs.sh
for f in drbd xcp-http-nbd-servers xenserver; do
    install -D -m 644 logrotate.d-$f %{buildroot}%{_sysconfdir}/logrotate.d/$f
done
install -D -m 644 blacklist-vfunc-drivers.conf bonding.conf mptbase.conf -t %{buildroot}%{_sysconfdir}/modprobe.d
install -D -m 644 motd.xs -t %{buildroot}%{_sysconfdir}
install -D -m 644 history.sh xcp-ng-prompt.sh -t %{buildroot}%{_sysconfdir}/profile.d
install -D -m 644 profile.d-xs.sh %{buildroot}%{_sysconfdir}/profile.d/xs.sh
install -D -m 644 90-dom0.conf 90-net.conf 91-net-ipv6.conf -t %{buildroot}%{_sysconfdir}/sysctl.d
install -D -m 644 chrony-wait.service.d-override.conf \
    %{buildroot}%{_sysconfdir}/systemd/system/chrony-wait.service.d/override.conf
for unit in fcoe lldpad openvswitch portreserve; do
    install -D -m 644 $unit.service.d-local.conf %{buildroot}%{_sysconfdir}/systemd/system/$unit.service.d/local.conf
done
install -D -m 644 vm.slice -t %{buildroot}%{_sysconfdir}/systemd/system
install -D -m 644 30-memory.rules 56-block-scsi-generic.rules 99-bridge.rules -t %{buildroot}%{_sysconfdir}/udev/rules.d
install -D -m 755 bfs-interfaces move-kernel-messages set-printk-console -t %{buildroot}/opt/xensource/libexec
install -D -m 644 fcoe_driver iscsi-bfs-dhcp xen-cmdline -t %{buildroot}/opt/xensource/libexec
install -D -m 644 curlrc %{buildroot}/root/.curlrc
install -D -m 644 wgetrc %{buildroot}/root/.wgetrc
install -D -m 644 update-issue -t %{buildroot}/sbin
install -D -m 644 iscsi-bfs-dhcp.service move-kernel-messages.service syslog.target \
    update-issue.service -t %{buildroot}%{_unitdir}
cd -

# Prevent spawning gettys on tty1 and tty2
# Not getty@tty1 and getty@tty2, whose masks a full preset-all removes: the presets disable getty@.service instead.
mkdir -p %{buildroot}%{_sysconfdir}/systemd/system
ln -s ../../../dev/null %{buildroot}%{_sysconfdir}/systemd/system/autovt@tty1.service
ln -s ../../../dev/null %{buildroot}%{_sysconfdir}/systemd/system/autovt@tty2.service

# HACK avoid overriding system setting with a broken one
sed -i '/^kernel.core_pattern=/ s/^/#/' %{buildroot}%{_sysconfdir}/sysctl.d/90-dom0.conf

install -D -m 644 %{_sourcedir}/89-xcpng.preset %{_sourcedir}/90-default.preset %{_sourcedir}/99-default-disable.preset \
    -t %{buildroot}%{_prefix}/lib/systemd/system-preset

# enable persistent systemd journal
install -d -m755 %{buildroot}/var/log/journal

# journald config overrides
install -d -m755 %{buildroot}%{_prefix}/lib/systemd/journald.conf.d
cat > %{buildroot}%{_prefix}/lib/systemd/journald.conf.d/00-xcpng.conf <<'EOF'
[Journal]
# allow use of 3G of the 3.3G log filesystem (default was 10%)
SystemMaxUse=3G
EOF

# Start chronyd once the management network is up. Started before, it could not resolve its servers, nor get those
# of DHCP: it only synchronized the clock at its next try, half a minute later, and xapi waits for it.
install -d -m755 %{buildroot}%{_prefix}/lib/systemd/system/chronyd.service.d
cat > %{buildroot}%{_prefix}/lib/systemd/system/chronyd.service.d/50-xcpng.conf <<'EOF'
[Unit]
Wants=network-online.target
After=network-online.target
EOF

# Show the status of the units at boot, like XCP-ng 8.3: the quiet of the kernel command line hides it but for
# failures, and the screen showed a blinking cursor until xsconsole.
install -d -m755 %{buildroot}%{_prefix}/lib/systemd/system.conf.d
cat > %{buildroot}%{_prefix}/lib/systemd/system.conf.d/50-xcpng.conf <<'EOF'
[Manager]
ShowStatus=yes
EOF

# place for users to set their own overrides
install -d -m755 %{buildroot}%{_sysconfdir}/systemd/journald.conf.d
cat > %{buildroot}%{_sysconfdir}/systemd/journald.conf.d/90-custom.conf <<'EOF'
# This file is reserved for user customisation, preserved on upgrade
EOF

# Add xcp-ng repo.  The [repo-id] has to match XAPI updater.py plugin.
install -d -m 755 %{buildroot}%{_sysconfdir}/yum.repos.d
cat > %{buildroot}%{_sysconfdir}/yum.repos.d/xcp-ng.repo <<'EOF'
# This file will be overwritten on upgrade, do not modify
[xcp-ng-base]
name=XCP-ng 9 proto
baseurl=https://updates.xcp-ng.org/9/9.0/incoming/x86_64_v2/
priority=1
failovermethod=priority
skip_if_unavailable=False
# nothing signed yet
#gpgkey=https://xcp-ng.org/RPM-GPG-KEY-xcpng
gpgcheck=0
EOF

# Permit ssh root login
install -d -m 700 %{buildroot}%{_sysconfdir}/ssh/sshd_config.d
# "30" sorts before Alma 10.0's "40" and leaves room for overriding
cat > %{buildroot}%{_sysconfdir}/ssh/sshd_config.d/30-xcpng.conf <<'EOF'
# This file will be overwritten on upgrade, do not modify
PermitRootLogin yes
EOF
cat > %{buildroot}%{_sysconfdir}/ssh/sshd_config.d/00-custom.conf <<'EOF'
# This file is reserved for user customisation, preserved on upgrade
EOF

# Distro key for RPM signature verification
install -d -m 755 %{buildroot}%{_sysconfdir}/pki/rpm-gpg
cat > %{buildroot}%{_sysconfdir}/pki/rpm-gpg/RPM-GPG-KEY-xcpng9 <<'EOF'
-----BEGIN PGP PUBLIC KEY BLOCK-----
Version: GnuPG v1

mQINBGruDxYBEACpHyGFugkR1Jqj9SAKeD5zCmX/yV+pI7eMM7UG59XZkx/4V1/p
HKrgsF4fBiH93sNjHhWoWKK9RPfMAlvBTRjO59s5Rl4El59WD9zPTdUxJeJDQLks
flXQjAyq9FtnErFK+jRT1i/b7bLsFuKzsz4Pskx3uSUCYxCf2ceUv0K0/NSJ9z3R
59VXI+4GlzgCSCwiggD5hpLNtF092nrnxUorVLqFPrBy+rP/aIXQ3Bjs/dzUz46j
GJPYX1vni6AxkADCvP4GSe2YgkKBvPc3nhcqjn1mnlr/EDVnuydqwFQjnr5lPjUM
bRbDXvqXaE4AaNc2m/q+SngQF478/JEh/hMt10/SLmvnvQf91JyiumlXpMcG9777
Tp2YoZp4OSAqY6Hm8CBWS2mTVKDdKwuAmBSx5XUMn85fuf9XgSh0BYvwPk3tCZ32
q5H5+YqGgVwWo+jT+gy8bRBLR8zOKfv6fll9bK1RH7FJHUdvsp6dIJqLeqsllONo
zFgR4ysOlGlT/mSsFokSHiOlOygH7bTXoiBzD0qgoRucrsbrxaUxKeZfiT+aUyfL
j3Vs8IDdlSXKuEwwllT/LeUXdwXyj6QCrCks/4wp9zBKNCraEeS9wh+XT2C6koyw
udZKIVn3msua40SLpr+orr1693CPO3JylLvYk3nzZIHh2VB7HUfLzvXPdwARAQAB
tEJYQ1AtbmcgOSBLZXkgKFhDUC1uZyA5IE9mZmljaWFsIFNpZ25pbmcgS2V5KSA8
c2VjdXJpdHlAeGNwLW5nLm9yZz6JAjgEEwEIACIFAmruDxYCGwMGCwkIBwMCBhUI
AgkKCwQWAgMBAh4BAheAAAoJEOX2E7m1AZb8CtwP/1KDzY7m/cL678BPkLlnf7S3
KrRBGv17KNX6CKH+l1hBkOazmFCfZFi5/zlIQYgRYuMuTxKeVuYAjqywd+oNS3Ot
j7ruUrT4y4pNgJMFxAUwfz6cKqezdhmXHKfNXKxedIDknhDOWgLf/6ZmCr3w0Ddp
Z/paFTZ1a9Y1bqiGH2hr0Z72EY2pAW0Wpjt3EXPFyqurhtpVKiZoRMX4pe72sA9x
cPNW7jsi4kf4U3Qb/s0AMVA8DVU+EiVOo0NTXlA1KVJiRpL0plngLy+O/Ho/9UTn
fW7VWAJGCsEfL0w3uHxbCfSGzGiGFPirAqovl6pzchdcuHqTZbZG0Z/mbXDO9QM1
vvDI2W7jdN/DbA5a4SqkyTAN9W9NkJrE/cdQ9zSvVPO6OI8r96z2bZ3P9aAp33IL
fq/5oioP+A5h1whIyuLwWRdJTA2/VqzbagCtkTnN2H0bIUZG379xQq8P/Z4nusOw
3yVR9J/vyw7W58YiRIusSsJaFFoZrjIfEoyeYrXnsa2I4E6/zX1i1CzDrs+52O6o
pst5Df3X1HOEHy0wIsjwZxH+oa41HchCNRy0phy5jJZf7nQyynhMOCPxoiKaagnU
WXkBeeAt8tYCd3Yo8OJfoLsRxKhEUhxD/Oc6WKWSJyLK4hG0wRppeeuk0ORs101w
7aLywW75OquORc0lJ4+z
=WlOg
-----END PGP PUBLIC KEY BLOCK-----
EOF

# Apply the presets once all the packages are installed. On the first installation, apply all of them, to disable the
# units enabled before then:
# - systemd applies all the presets when it is installed, before ours exist;
# - the packages installed before this one apply their presets without ours;
# - some packages enable their units in their scriptlets, whatever the presets say.
# On an update, only enable units, not to disable those enabled by hand.
%post
if [ $1 -eq 1 ]; then
    mkdir -p %{_localstatedir}/lib/rpm-state/%{name}
    touch %{_localstatedir}/lib/rpm-state/%{name}/first-install
fi
%systemd_post move-kernel-messages.service
%systemd_post update-issue.service
%systemd_post vm.slice

# Add myhostname to the hosts line of nsswitch.conf if it is not there already.
# This needs to be kept until the next upgrade-only release after 8.0.
grep -q '^hosts:.*myhostname' %{_sysconfdir}/nsswitch.conf || sed -i 's/^hosts:.*/\0 myhostname/' %{_sysconfdir}/nsswitch.conf

# Add ntp configuration to /etc/sysconfig/network which is written
# normally by the installer.
# This needs to be kept until the next upgrade-only release after 8.0.
grep -q '^NTPSERVERARGS=' %{_sysconfdir}/sysconfig/network || echo 'NTPSERVERARGS="iburst prefer"' >> %{_sysconfdir}/sysconfig/network

%preun
%systemd_preun move-kernel-messages.service
%systemd_preun update-issue.service
%systemd_preun vm.slice

%postun
%systemd_postun move-kernel-messages.service
%systemd_postun update-issue.service
%systemd_postun vm.slice

%posttrans
if [ -e %{_localstatedir}/lib/rpm-state/%{name}/first-install ]; then
    systemctl preset-all || :
    rm -rf %{_localstatedir}/lib/rpm-state/%{name}
else
    systemctl preset-all --preset-mode=enable-only || :
fi

%files
%config(noreplace) %{_sysconfdir}/ssh/sshd_config.d/00-custom.conf
%config %{_sysconfdir}/ssh/sshd_config.d/30-xcpng.conf
%config(noreplace) %{_sysconfdir}/systemd/journald.conf.d/90-custom.conf
%{_sysconfdir}/pki/rpm-gpg/RPM-GPG-KEY-xcpng9
%{_sysconfdir}/yum.repos.d/
%{_prefix}/lib/systemd/
/var/log/journal/

# the files of xcp-ng-release-config
%defattr(0644,root,root,0755)
%config(noreplace) %{_sysconfdir}/modprobe.d/*.conf
%config(noreplace) %{_sysconfdir}/motd.xs
%config(noreplace) %{_sysconfdir}/profile.d/*.sh
%config(noreplace) %{_sysconfdir}/sysctl.d/*.conf
%{_sysconfdir}/logrotate.d/*
%{_sysconfdir}/udev/rules.d/*.rules
%{_sysconfdir}/systemd/system/*
# XCP-ng 8.3: we don't ship the xenserver.conf file
# If more useful files were added since in xapi.conf.d, re-enable this.
#%%{_sysconfdir}/xapi.conf.d/*.conf
# %%{_unitdir}/* is already listed above, in %%{_prefix}/lib/systemd/
%attr(0755,-,-) /sbin/update-issue
%attr(0755,-,-) /opt/xensource/libexec/xen-cmdline
%attr(0755,-,-) /opt/xensource/libexec/bfs-interfaces
%attr(0755,-,-) /opt/xensource/libexec/iscsi-bfs-dhcp
%attr(0755,-,-) /opt/xensource/libexec/fcoe_driver
%attr(0755,-,-) %{_sysconfdir}/dhcp/dhclient.d/xs.sh

# kernel logging to VT2
%attr(0755,-,-) /opt/xensource/libexec/move-kernel-messages
%attr(0755,-,-) /opt/xensource/libexec/set-printk-console

# harden ciphers / TLS version used by curl/wget
/root/.curlrc
/root/.wgetrc

%changelog
* Mon Dec 07 2026 Gaëtan Lehmann <gaetan.lehmann@vates.tech> - 0-3
- Move the presets from xcp-ng-release-presets, with disable * after those of systemd
- Drop the masks of stunnel.service and sshd.socket, which disable * covers
- Ship the presets of AlmaLinux 10, and only what differs from them in ours
- Disable iscsi-starter and iscsi-onboot
- Disable xs-fcoe and the units of FCoE
- Start chronyd once the network is online
- Move the configuration from xcp-ng-release-config
- Require logrotate and grep, rather than patch
- Drop xs-fcoe
- Run the Python scripts with python3
- Drop the shebangs of the profile.d scripts
- Mask the units by relative symlinks
- Disable getty@.service, rather than mask getty@tty1 and getty@tty2
- Show the status of the units at boot

* Fri Nov 27 2026 Yann Dirson <yann.dirson@vates.tech> - 0-2
- mask stunnel.service
- mask sshd.socket

* Mon Nov 09 2026 Yann Dirson <yann.dirson@vates.tech> - 0-1
- Initial release
- Enable persistent systemd journal with suitably large size, enable user overrides
- Ship xcp-ng.repo, previously in xcp-ng-release
- Permit ssh root login
- Include GPG key for XCP-ng 9
