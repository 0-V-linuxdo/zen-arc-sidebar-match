#!/usr/bin/env bash
set -euo pipefail

MOD_ID="a94f327c-60d0-4a24-b070-2cfcad693f43"
REPO_SLUG="0-V-linuxdo/zen-arc-sidebar-match"
REF="${ARC_SIDEBAR_REF:-main}"
MODE="${1:-}"
PLIST_LABEL="com.0vlinuxdo.zen-arc-sidebar-match.updater"
PLIST_PATH="${HOME}/Library/LaunchAgents/${PLIST_LABEL}.plist"
AUTO_SCRIPT_DIR="${HOME}/.local/share/zen-arc-sidebar-match"
AUTO_SCRIPT_PATH="${AUTO_SCRIPT_DIR}/auto-update.sh"

if [ "${MODE}" = "--disable-auto-update" ]; then
  if [ "$(uname -s)" = "Darwin" ] && [ -f "${PLIST_PATH}" ]; then
    launchctl bootout "gui/$(id -u)" "${PLIST_PATH}" 2>/dev/null || launchctl unload "${PLIST_PATH}" 2>/dev/null || true
    rm -f "${PLIST_PATH}"
  fi
  rm -f "${AUTO_SCRIPT_PATH}"
  echo "Disabled Arc Match background auto-updater."
  exit 0
fi

RESOLVED_REF="${REF}"
if [ "${MODE}" != "--local" ]; then
  if [[ ! "${REF}" =~ ^[0-9a-f]{40}$ ]]; then
    REMOTE_SHA="$(curl -fsSL --connect-timeout 4 --max-time 6 -H "Accept: application/vnd.github.sha" "https://api.github.com/repos/${REPO_SLUG}/commits/${REF}" 2>/dev/null | tr -d '[:space:]' || true)"
    if [[ "${REMOTE_SHA}" =~ ^[0-9a-f]{40}$ ]]; then
      RESOLVED_REF="${REMOTE_SHA}"
    elif [ "${REF}" = "main" ]; then
      JSD_VER="$(curl -fsSL --connect-timeout 4 --max-time 6 "https://data.jsdelivr.com/v1/packages/gh/${REPO_SLUG}/resolved?specifier=latest" 2>/dev/null | /usr/bin/perl -MJSON::PP -0777 -ne 'my $d = eval { decode_json($_) }; print $d->{version} // "" if $d' || true)"
      if [[ "${JSD_VER}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
        RESOLVED_REF="v${JSD_VER}"
      fi
    fi
  fi
fi

RAW_BASE="https://raw.githubusercontent.com/${REPO_SLUG}/${RESOLVED_REF}"
CDN_BASE="https://cdn.jsdelivr.net/gh/${REPO_SLUG}@${RESOLVED_REF}"
TS="$(date +%s)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

CORE_FILES=(theme.json chrome.css readme.md preferences.json preferences.zh-CN.json)

fetch_remote_file() {
  local rel="$1"
  local dest="$2"
  local optional="${3:-0}"
  if curl -fsSL --connect-timeout 8 --max-time 45 -H "Cache-Control: no-cache" "${RAW_BASE}/${rel}?t=${TS}" -o "${dest}" 2>/dev/null; then
    return 0
  fi
  if curl -fsSL --connect-timeout 8 --max-time 45 "${CDN_BASE}/${rel}" -o "${dest}" 2>/dev/null; then
    return 0
  fi
  if [ "${optional}" = "1" ]; then
    return 0
  fi
  echo "Failed to download ${rel} from GitHub Raw or jsDelivr CDN." >&2
  return 1
}

if [ "${MODE}" = "--local" ]; then
  SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
  for f in "${CORE_FILES[@]}"; do
    cp "${SRC_DIR}/${f}" "${TMP_DIR}/${f}"
  done
  if [ -f "${SRC_DIR}/image.png" ]; then
    cp "${SRC_DIR}/image.png" "${TMP_DIR}/image.png"
  fi
else
  for f in "${CORE_FILES[@]}"; do
    fetch_remote_file "${f}" "${TMP_DIR}/${f}" 0
  done
  fetch_remote_file "image.png" "${TMP_DIR}/image.png" 1
fi

perl -MJSON::PP -MFile::Path=make_path -MFile::Copy=copy -e '
  use strict;
  use warnings;

  my ($tmp_dir, $mod_id) = @ARGV;
  my $home = $ENV{HOME} || die "HOME not set\n";

  sub read_file {
    my ($p) = @_;
    open my $fh, "<:raw", $p or die "Cannot read $p: $!\n";
    local $/;
    my $c = <$fh>;
    close $fh;
    return $c;
  }

  sub write_file_atomic {
    my ($p, $c) = @_;
    my $tmp = "$p.tmp.$$";
    open my $fh, ">:raw", $tmp or die "Cannot write $tmp: $!\n";
    print $fh $c;
    close $fh or die "Cannot close $tmp: $!\n";
    rename($tmp, $p) or die "Cannot rename $tmp -> $p: $!\n";
  }

  sub copy_file_atomic {
    my ($src, $dst) = @_;
    my $tmp = "$dst.tmp.$$";
    copy($src, $tmp) or die "Copy $src -> $tmp failed: $!\n";
    rename($tmp, $dst) or die "Rename $tmp -> $dst failed: $!\n";
  }

  my $json = JSON::PP->new->utf8->pretty->canonical;
  my $theme_meta = $json->decode(read_file("$tmp_dir/theme.json"));
  my $mod_css = read_file("$tmp_dir/chrome.css");
  $mod_css =~ s/\n+\z//;

  my @roots = (
    "$home/Library/Application Support/zen/Profiles",
    "$home/.zen",
    "$home/.config/zen",
    ($ENV{APPDATA} ? ("$ENV{APPDATA}/zen/Profiles") : ()),
  );

  my %seen_profs;
  my @prof_list;
  for my $ini_base (
    "$home/Library/Application Support/zen",
    "$home/.zen",
    "$home/.config/zen",
    ($ENV{APPDATA} ? ("$ENV{APPDATA}/zen") : ()),
  ) {
    next unless defined $ini_base && -f "$ini_base/profiles.ini";
    my $ini = read_file("$ini_base/profiles.ini");
    my ($in_prof, $is_rel, $p_val) = (0, 1, undef);
    for my $raw_line (split /\r?\n/, $ini . "\n[END]") {
      $raw_line =~ s/^\s+|\s+$//g;
      if ($raw_line =~ /^\[(.+)\]$/) {
        my $sec = $1;
        if ($in_prof && defined $p_val && length $p_val) {
          my $full = $is_rel ? "$ini_base/$p_val" : $p_val;
          if (-d $full && !$seen_profs{$full}++) {
            push @prof_list, $full;
          }
        }
        $in_prof = ($sec =~ /^Profile\d+$/i) ? 1 : 0;
        ($is_rel, $p_val) = (1, undef);
      } elsif ($in_prof && $raw_line =~ /^IsRelative\s*=\s*(\d+)$/i) {
        $is_rel = int($1);
      } elsif ($in_prof && $raw_line =~ /^Path\s*=\s*(.+)$/i) {
        $p_val = $1;
      }
    }
  }

  for my $root (@roots) {
    next unless defined $root && -d $root;
    opendir(my $dh, $root) or next;
    my @entries = sort grep { $_ ne "." && $_ ne ".." } readdir($dh);
    closedir($dh);
    for my $name (@entries) {
      my $full = "$root/$name";
      if (-d $full && !$seen_profs{$full}++) {
        push @prof_list, $full;
      }
    }
  }

  my $updated = 0;
  for my $prof (@prof_list) {
      next unless -d $prof;
      next unless (-f "$prof/prefs.js" || -f "$prof/zen-themes.json");

      my $mod_dir = "$prof/chrome/zen-themes/$mod_id";
      make_path($mod_dir);
      for my $fn (qw(theme.json chrome.css readme.md preferences.json preferences.zh-CN.json)) {
        copy_file_atomic("$tmp_dir/$fn", "$mod_dir/$fn");
      }
      if (-f "$tmp_dir/image.png") {
        copy_file_atomic("$tmp_dir/image.png", "$mod_dir/image.png");
      }

      my $profile_enabled = 1;
      for my $idx (0, 1) {
        my $zp = $idx == 0 ? "$prof/zen-themes.json" : "$prof/chrome/zen-themes.json";
        next if ($idx == 1 && !-f $zp);
        my $data = {};
        if (-f $zp) {
          eval { $data = $json->decode(read_file($zp)); };
          $data = {} unless ref($data) eq "HASH";
        }
        my $enabled = JSON::PP::true;
        if (exists $data->{$mod_id} && ref($data->{$mod_id}) eq "HASH" && exists $data->{$mod_id}{enabled}) {
          $enabled = $data->{$mod_id}{enabled} ? JSON::PP::true : JSON::PP::false;
        }
        if ($idx == 0) {
          $profile_enabled = $enabled ? 1 : 0;
        }
        my %entry = %{$theme_meta};
        $entry{enabled} = $enabled;
        $data->{$mod_id} = \%entry;
        write_file_atomic($zp, $json->encode($data));
      }

      if ($profile_enabled) {
        my $zt_css = "$prof/chrome/zen-themes.css";
        my $nl = chr(10);
        my $safe_name = ($theme_meta->{name} // "Arc Match");
        my $safe_desc = ($theme_meta->{description} // "");
        my $safe_auth = ($theme_meta->{author} // "");
        for ($safe_name, $safe_desc, $safe_auth) { s/\*\///g; }
        my $start_marker = "/* Name: $safe_name */" . $nl;
        my $legacy_marker = "/* Name: Arc Sidebar Match */" . $nl;
        my $raw_banner = "/* 0. Arc Match Foundation Layer";
        my $mod_header = $start_marker
          . "/* Description: $safe_desc */" . $nl
          . "/* Author: \@$safe_auth */" . $nl;
        my $gen_hdr = "/* Zen Mods - Generated by ZenMods." . $nl
          . " * FILE GENERATED AT: " . scalar(localtime()) . $nl
          . " */" . $nl . $nl;

        if (-f $zt_css) {
          my $old = read_file($zt_css);
          my $i0 = index($old, $start_marker);
          if ($i0 == -1) {
            $i0 = index($old, $legacy_marker);
          }
          if ($i0 == -1 && index($old, "/* Name: ") == -1 && index($old, $raw_banner) != -1) {
            write_file_atomic($zt_css, $gen_hdr . $mod_header . $mod_css . $nl . $nl . "/* End of Zen Mods */" . $nl);
          } elsif ($i0 != -1) {
            my $after = $i0 + length($start_marker);
            my $p_name = index($old, "/* Name: ", $after);
            my $p_end  = index($old, "/* End of Zen Mods */", $after);
            my $i1 = -1;
            if ($p_name != -1 && $p_end != -1) { $i1 = $p_name < $p_end ? $p_name : $p_end; }
            elsif ($p_name != -1) { $i1 = $p_name; }
            elsif ($p_end != -1)  { $i1 = $p_end; }
            if ($i1 != -1) {
              write_file_atomic($zt_css, substr($old, 0, $i0) . $mod_header . $mod_css . $nl . $nl . substr($old, $i1));
            } else {
              write_file_atomic($zt_css, substr($old, 0, $i0) . $mod_header . $mod_css . $nl . $nl . "/* End of Zen Mods */" . $nl);
            }
          } else {
            my $p_end = index($old, "/* End of Zen Mods */");
            if ($p_end != -1) {
              write_file_atomic($zt_css, substr($old, 0, $p_end) . $mod_header . $mod_css . $nl . $nl . substr($old, $p_end));
            } else {
              $old =~ s/\s+\z//;
              write_file_atomic($zt_css, $old . $nl . $nl . $mod_header . $mod_css . $nl . $nl . "/* End of Zen Mods */" . $nl);
            }
          }
        } else {
          write_file_atomic($zt_css, $gen_hdr . $mod_header . $mod_css . $nl . $nl . "/* End of Zen Mods */" . $nl);
        }
      }

      # Deduplicate any legacy embedded full-copy of Arc Match in userChrome.css when zen-themes is active,
      # while strictly preserving personal-overrides-only userChrome.css files untouched!
      my $uc_css = "$prof/chrome/userChrome.css";
      my $p_marker = "/* === Personal Profile Overrides";
      if (-f $uc_css) {
        my $uc_old = read_file($uc_css);
        if (index($uc_old, "/* 0. Arc Match Foundation Layer") != -1) {
          my $p_idx = rindex($uc_old, $p_marker);
          if ($profile_enabled) {
            if ($p_idx != -1) {
              write_file_atomic($uc_css, substr($uc_old, $p_idx));
            } else {
              unlink($uc_css);
            }
          } else {
            if ($p_idx != -1) {
              write_file_atomic($uc_css, $mod_css . "\n\n" . substr($uc_old, $p_idx));
            } else {
              write_file_atomic($uc_css, $mod_css . "\n");
            }
          }
        }
      }

      print "Updated profile: $prof -> v$theme_meta->{version}\n";
      $updated++;
  }
  die "No Zen Browser profiles found.\n" if $updated == 0;
  print "Tip: Zen\x27s built-in \"Check for updates\" button only hot-reloads local files (it cannot fetch from GitHub). If Zen is open, click \"Check for updates\" in Settings -> Zen Mods now to apply v$theme_meta->{version} live without restarting.\n";
' "$TMP_DIR" "$MOD_ID"

mkdir -p "${AUTO_SCRIPT_DIR}"
INSTALL_MODE_TAG="remote"
if [ "${MODE}" = "--local" ]; then
  INSTALL_MODE_TAG="local"
fi
INSTALLED_VER="$(perl -MJSON::PP -0777 -ne 'my $d = eval { decode_json($_) }; print $d->{version} // "" if $d' "${TMP_DIR}/theme.json" || true)"
CHROME_SHA="$(shasum -a 256 "${TMP_DIR}/chrome.css" 2>/dev/null | awk '{print $1}' || sha256sum "${TMP_DIR}/chrome.css" 2>/dev/null | awk '{print $1}' || true)"
perl -MJSON::PP -e '
  use strict;
  use warnings;
  my ($p, $mode, $ver, $ref, $sha) = @ARGV;
  my $j = JSON::PP->new->utf8->pretty->canonical->encode({
    mode => $mode,
    version => $ver,
    resolved_ref => $ref,
    chrome_sha256 => $sha,
    updated_at_epoch => time(),
  });
  my $tmp = "$p.tmp.$$";
  open(my $fh, ">:raw", $tmp) or die "Cannot write $tmp: $!\n";
  print {$fh} $j or die "Print failed: $!\n";
  close($fh) or die "Close failed: $!\n";
  rename($tmp, $p) or die "Rename failed: $!\n";
' "${AUTO_SCRIPT_DIR}/install-state.json" "${INSTALL_MODE_TAG}" "${INSTALLED_VER}" "${RESOLVED_REF}" "${CHROME_SHA}"

if [ "${MODE}" = "--enable-auto-update" ]; then
  if [ "$(uname -s)" != "Darwin" ]; then
    echo "Note: --enable-auto-update LaunchAgent currently targets macOS. On Linux, schedule install.sh via cron or systemd --user."
    exit 0
  fi
  mkdir -p "${AUTO_SCRIPT_DIR}" "${HOME}/Library/LaunchAgents"
  cat > "${AUTO_SCRIPT_PATH}" << 'EOF'
#!/usr/bin/env bash
set -euo pipefail
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin"
REPO_SLUG="0-V-linuxdo/zen-arc-sidebar-match"
MOD_ID="a94f327c-60d0-4a24-b070-2cfcad693f43"
STATE_FILE="${HOME}/.local/share/zen-arc-sidebar-match/install-state.json"
if [ -f "${STATE_FILE}" ] && [ "${ARC_SIDEBAR_FORCE_REMOTE:-0}" != "1" ]; then
  INST_MODE="$(/usr/bin/perl -MJSON::PP -0777 -ne 'my $d = eval { decode_json($_) }; print $d->{mode} // "" if $d' "${STATE_FILE}" 2>/dev/null || true)"
  [ "${INST_MODE}" = "local" ] && exit 0
fi
LAST_REF=""
if [ -f "${STATE_FILE}" ]; then
  LAST_REF="$(/usr/bin/perl -MJSON::PP -0777 -ne 'my $d = eval { decode_json($_) }; print $d->{resolved_ref} // "" if $d' "${STATE_FILE}" 2>/dev/null || true)"
fi
SHA="$(curl -fsSL --connect-timeout 4 --max-time 6 -H "Accept: application/vnd.github.sha" "https://api.github.com/repos/${REPO_SLUG}/commits/main" 2>/dev/null | tr -d '[:space:]' || true)"
if [[ ! "${SHA}" =~ ^[0-9a-f]{40}$ ]]; then
  JSD_VER="$(curl -fsSL --connect-timeout 4 --max-time 6 "https://data.jsdelivr.com/v1/packages/gh/${REPO_SLUG}/resolved?specifier=latest" 2>/dev/null | /usr/bin/perl -MJSON::PP -0777 -ne 'my $d = eval { decode_json($_) }; print $d->{version} // "" if $d' || true)"
  if [[ "${JSD_VER}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    SHA="v${JSD_VER}"
  else
    SHA="main"
  fi
fi
THEME_JSON="$(curl -fsSL --connect-timeout 6 --max-time 15 "https://cdn.jsdelivr.net/gh/${REPO_SLUG}@${SHA}/theme.json" 2>/dev/null || curl -fsSL --connect-timeout 6 --max-time 15 "https://raw.githubusercontent.com/${REPO_SLUG}/${SHA}/theme.json" 2>/dev/null || true)"
REMOTE_VER="$(printf '%s' "${THEME_JSON}" | /usr/bin/perl -MJSON::PP -0777 -ne 'my $d = eval { decode_json($_) }; print $d->{version} // "" if $d' || true)"
[ -z "${REMOTE_VER}" ] && exit 0
NEED_UPDATE=0
for ZT in "${HOME}/Library/Application Support/zen/Profiles"/*/zen-themes.json; do
  [ -f "${ZT}" ] || continue
  LOCAL_VER="$(/usr/bin/perl -MJSON::PP -0777 -ne 'my $d = eval { decode_json($_) }; print $d->{"'"${MOD_ID}"'"}{version} // "" if $d' "${ZT}" || true)"
  [ -z "${LOCAL_VER}" ] && continue
  CMP="$(/usr/bin/perl -e '
    my ($r, $l) = @ARGV;
    my @rv = map { int($_) } split(/\./, $r);
    my @lv = map { int($_) } split(/\./, $l);
    my $n = @rv > @lv ? scalar(@rv) : scalar(@lv);
    my $c = 0;
    for (my $i = 0; $i < $n; $i++) {
      my $a = $rv[$i] // 0;
      my $b = $lv[$i] // 0;
      if ($a != $b) { $c = ($a > $b) ? 1 : -1; last; }
    }
    print $c;
  ' "${REMOTE_VER}" "${LOCAL_VER}" 2>/dev/null || echo 0)"
  if [ "${CMP}" = "1" ]; then
    NEED_UPDATE=1
    break
  elif [ "${CMP}" = "0" ] && [[ "${SHA}" =~ ^[0-9a-f]{40}$ ]] && [ -n "${LAST_REF}" ] && [ "${LAST_REF}" != "${SHA}" ]; then
    NEED_UPDATE=1
    break
  fi
done
if [ "${NEED_UPDATE}" = "1" ]; then
  INST_SH="$(curl -fsSL --connect-timeout 6 --max-time 15 "https://cdn.jsdelivr.net/gh/${REPO_SLUG}@${SHA}/install.sh" 2>/dev/null || curl -fsSL --connect-timeout 6 --max-time 15 "https://raw.githubusercontent.com/${REPO_SLUG}/${SHA}/install.sh" 2>/dev/null || true)"
  [ -n "${INST_SH}" ] && ARC_SIDEBAR_REF="${SHA}" /bin/bash -c "${INST_SH}"
fi
EOF
  chmod +x "${AUTO_SCRIPT_PATH}"
  cat > "${PLIST_PATH}" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>${PLIST_LABEL}</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>${AUTO_SCRIPT_PATH}</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>StartInterval</key>
  <integer>14400</integer>
  <key>StandardOutPath</key>
  <string>/tmp/${PLIST_LABEL}.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/${PLIST_LABEL}.err</string>
</dict>
</plist>
EOF
  launchctl bootout "gui/$(id -u)" "${PLIST_PATH}" 2>/dev/null || launchctl unload "${PLIST_PATH}" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "${PLIST_PATH}" 2>/dev/null || launchctl load "${PLIST_PATH}"
  echo "Enabled Arc Match macOS background auto-updater (checks GitHub every 4 hours & at login)."
fi
