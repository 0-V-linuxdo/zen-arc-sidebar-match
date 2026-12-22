#!/bin/sh
# Arc Match -- Direct GitHub Installer & Updater for Zen Browser
# Zero-dependency macOS & Linux updater (uses stock Perl 5 JSON::PP; no Xcode CLT required).
# Bypasses ZenMods.mjs hardcoded zen-browser.github.io/theme-store lookup for
# self-hosted GitHub mods, syncing <profile>/zen-themes.json, chrome/zen-themes,
# chrome/zen-themes.css (including fresh-profile first install), and optional
# chrome/userChrome.css across all profiles. Pass --local to install from a local checkout.
set -eu

MOD_ID="a94f327c-60d0-4a24-b070-2cfcad693f43"
REF="${ARC_SIDEBAR_REF:-main}"
RAW_BASE="https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/${REF}"
TS="$(date +%s)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

if [ "${1:-}" = "--local" ]; then
  SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
  for f in theme.json chrome.css readme.md preferences.json preferences.zh-CN.json; do
    cp "${SRC_DIR}/${f}" "${TMP_DIR}/${f}"
  done
else
  for f in theme.json chrome.css readme.md preferences.json preferences.zh-CN.json; do
    curl -fsSL -H "Cache-Control: no-cache" "${RAW_BASE}/${f}?t=${TS}" -o "${TMP_DIR}/${f}"
  done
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

  sub write_file {
    my ($p, $c) = @_;
    open my $fh, ">:raw", $p or die "Cannot write $p: $!\n";
    print $fh $c;
    close $fh;
  }

  my $json = JSON::PP->new->utf8->pretty->canonical;
  my $theme_meta = $json->decode(read_file("$tmp_dir/theme.json"));
  my $mod_css = read_file("$tmp_dir/chrome.css");
  $mod_css =~ s/\n+\z//;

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
        copy("$tmp_dir/$fn", "$mod_dir/$fn") or die "Copy $fn failed: $!\n";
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
        write_file($zp, $json->encode($data));
      }

      if ($profile_enabled) {
        my $zt_css = "$prof/chrome/zen-themes.css";
        my $nl = chr(10);
        my $start_marker = "/* Name: $theme_meta->{name} */" . $nl;
        my $legacy_marker = "/* Name: Arc Sidebar Match */" . $nl;
        my $mod_header = $start_marker
          . "/* Description: $theme_meta->{description} */" . $nl
          . "/* Author: \@$theme_meta->{author} */" . $nl;
        if (-f $zt_css) {
          my $old = read_file($zt_css);
          my $i0 = index($old, $start_marker);
          my $matched_len = length($start_marker);
          if ($i0 == -1) {
            $i0 = index($old, $legacy_marker);
            $matched_len = length($legacy_marker);
          }
          if ($i0 != -1) {
            my $after = $i0 + $matched_len;
            my $p_name = index($old, "/* Name: ", $after);
            my $p_end  = index($old, "/* End of Zen Mods */", $after);
            my $i1 = -1;
            if ($p_name != -1 && $p_end != -1) { $i1 = $p_name < $p_end ? $p_name : $p_end; }
            elsif ($p_name != -1) { $i1 = $p_name; }
            elsif ($p_end != -1)  { $i1 = $p_end; }
            if ($i1 != -1) {
              write_file($zt_css, substr($old, 0, $i0) . $mod_header . $mod_css . $nl . $nl . substr($old, $i1));
            } else {
              write_file($zt_css, substr($old, 0, $i0) . $mod_header . $mod_css . $nl . $nl . "/* End of Zen Mods */" . $nl);
            }
          } else {
            my $p_end = index($old, "/* End of Zen Mods */");
            if ($p_end != -1) {
              write_file($zt_css, substr($old, 0, $p_end) . $mod_header . $mod_css . $nl . $nl . substr($old, $p_end));
            } else {
              $old =~ s/\s+\z//;
              write_file($zt_css, $old . $nl . $nl . $mod_header . $mod_css . $nl . $nl . "/* End of Zen Mods */" . $nl);
            }
          }
        } else {
          my $gen_hdr = "/* Zen Mods - Generated by ZenMods." . $nl
            . " * FILE GENERATED AT: " . scalar(localtime()) . $nl
            . " */" . $nl . $nl;
          write_file($zt_css, $gen_hdr . $mod_header . $mod_css . $nl . $nl . "/* End of Zen Mods */" . $nl);
        }
      }

      my $uc_css = "$prof/chrome/userChrome.css";
      my $p_marker = "/* === Personal Profile Overrides";
      if (-f $uc_css) {
        my $uc_old = read_file($uc_css);
        my $p_idx = rindex($uc_old, $p_marker);
        if ($p_idx != -1) {
          write_file($uc_css, $mod_css . "\n\n" . substr($uc_old, $p_idx));
        }
      }

      print "Updated profile: $prof -> v$theme_meta->{version}\n";
      $updated++;
    }
  }
  die "No Zen Browser profiles found.\n" if $updated == 0;
' "$TMP_DIR" "$MOD_ID"
