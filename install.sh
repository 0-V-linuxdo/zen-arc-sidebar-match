#!/bin/sh
# Arc Sidebar Match -- Direct GitHub Installer & Updater for Zen Browser
# Zero-dependency macOS & Linux updater (uses stock Perl 5 JSON::PP; no Xcode CLT required).
# Bypasses ZenMods.mjs hardcoded zen-browser.github.io/theme-store lookup for
# self-hosted GitHub mods, syncing <profile>/zen-themes.json, chrome/zen-themes,
# chrome/zen-themes.css, and optional chrome/userChrome.css across all profiles.
set -eu

MOD_ID="a94f327c-60d0-4a24-b070-2cfcad693f43"
REF="${ARC_SIDEBAR_REF:-main}"
RAW_BASE="https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/${REF}"
TS="$(date +%s)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

for f in theme.json chrome.css readme.md preferences.json preferences.zh-CN.json; do
  curl -fsSL -H "Cache-Control: no-cache" "${RAW_BASE}/${f}?t=${TS}" -o "${TMP_DIR}/${f}"
done

perl -MJSON::PP -MFile::Path=make_path -MFile::Copy=copy -e '
  use strict;
  use warnings;

  my ($tmp_dir, $mod_id) = @ARGV;
  my $home = $ENV{HOME} || die "HOME not set
";

  sub read_file {
    my ($p) = @_;
    open my $fh, "<:raw", $p or die "Cannot read $p: $!
";
    local $/;
    my $c = <$fh>;
    close $fh;
    return $c;
  }

  sub write_file {
    my ($p, $c) = @_;
    open my $fh, ">:raw", $p or die "Cannot write $p: $!
";
    print $fh $c;
    close $fh;
  }

  my $json = JSON::PP->new->utf8->pretty->canonical;
  my $theme_meta = $json->decode(read_file("$tmp_dir/theme.json"));
  my $mod_css = read_file("$tmp_dir/chrome.css");
  $mod_css =~ s/
+\z//;

  my @roots = (
    "$home/Library/Application Support/zen/Profiles",
    "$home/.zen",
    "$home/.config/zen",
  );

  my $updated = 0;
  for my $root (@roots) {
    next unless -d $root;
    opendir(my $dh, $root) or next;
    my @entries = sort grep { $_ ne "." && $_ ne ".." } readdir($dh);
    closedir($dh);

    for my $name (@entries) {
      my $prof = "$root/$name";
      next unless -d $prof;
      next unless (-f "$prof/prefs.js" || -f "$prof/zen-themes.json");

      my $mod_dir = "$prof/chrome/zen-themes/$mod_id";
      make_path($mod_dir);
      for my $fn (qw(theme.json chrome.css readme.md preferences.json preferences.zh-CN.json)) {
        copy("$tmp_dir/$fn", "$mod_dir/$fn") or die "Copy $fn failed: $!
";
      }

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
        my %entry = %{$theme_meta};
        $entry{enabled} = $enabled;
        $data->{$mod_id} = \%entry;
        write_file($zp, $json->encode($data));
      }

      my $zt_css = "$prof/chrome/zen-themes.css";
      my $start_marker = "/* Name: Arc Sidebar Match */
";
      if (-f $zt_css) {
        my $old = read_file($zt_css);
        my $i0 = index($old, $start_marker);
        if ($i0 != -1) {
          my $after = $i0 + length($start_marker);
          my $p_name = index($old, "/* Name: ", $after);
          my $p_end  = index($old, "/* End of Zen Mods */", $after);
          my $i1 = -1;
          if ($p_name != -1 && $p_end != -1) { $i1 = $p_name < $p_end ? $p_name : $p_end; }
          elsif ($p_name != -1) { $i1 = $p_name; }
          elsif ($p_end != -1)  { $i1 = $p_end; }
          if ($i1 != -1) {
            write_file($zt_css, substr($old, 0, $after) . $mod_css . "

" . substr($old, $i1));
          }
        }
      }

      my $uc_css = "$prof/chrome/userChrome.css";
      my $p_marker = "/* === Personal Profile Overrides";
      if (-f $uc_css) {
        my $uc_old = read_file($uc_css);
        my $p_idx = rindex($uc_old, $p_marker);
        if ($p_idx != -1) {
          write_file($uc_css, $mod_css . "

" . substr($uc_old, $p_idx));
        }
      }

      print "Updated profile: $prof -> v$theme_meta->{version}
";
      $updated++;
    }
  }
  die "No Zen Browser profiles found.
" if $updated == 0;
' "$TMP_DIR" "$MOD_ID"
