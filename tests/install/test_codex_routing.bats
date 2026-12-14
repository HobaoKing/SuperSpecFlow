#!/usr/bin/env bats
load '../lib/test_helper'

# 使用带空格的临时 HOME，直接从规范源取入口，避免把某一版文案写死在测试中。
setup() {
  export HOME="$BATS_TEST_TMPDIR/test home"
  mkdir -p "$HOME/.codex"
  target="$HOME/.codex/AGENTS.md"
  include="@$HOME/.codex/superspecflow/AGENTS.global.md"
  hint="$(grep '^SuperSpecFlow 入口｜' "$REPO_ROOT/routing/default.routing.md")"
  install="$REPO_ROOT/scripts/install-global.sh"
  doctor="$REPO_ROOT/scripts/doctor.sh"
  uninstall="$REPO_ROOT/scripts/uninstall-global.sh"
}

@test "新装只向 Codex 写入七入口摘要和路径，重复同步不叠加" {
  bash "$install" --all --yes
  printf '%s\n' "$include" "$hint" > "$HOME/expected"
  cmp "$HOME/expected" "$target"
  for skill in "$REPO_ROOT"/skills/ssf-*; do
    [[ "$hint" == *"${skill##*/}"* ]]
  done
  ! grep -Fxq "$hint" "$HOME/.claude/CLAUDE.md" "$HOME/.gemini/GEMINI.md"
  bash "$install" --codex-only --yes --append
  cmp "$HOME/expected" "$target"
  bash "$doctor" --codex-only
  bash "$uninstall" --codex-only
  [ ! -e "$target" ]
}

@test "旧路径单独存在时保持用户文件，显式追加只补摘要，卸载保留软链权限和末行" {
  printf 'USER\n%s\nno final newline' "$include" > "$HOME/rules"
  chmod 640 "$HOME/rules"
  ln -s ../rules "$target"
  cp "$target" "$HOME/original"
  run bash "$install" --codex-only --yes
  [ "$status" -eq 0 ]
  [[ "$output" == *"尚未接入"* ]]
  cmp "$HOME/original" "$target"
  run bash "$doctor" --codex-only
  [ "$status" -eq 1 ]
  [[ "$output" == *DISCONNECTED* ]]
  run bash "$install" --codex-only --append --yes
  [ "$status" -eq 0 ]
  [[ "$output" == *"appended SuperSpecFlow routing summary to $target"* ]] || return 1
  [ "$(grep -Fxc "$include" "$target")" -eq 1 ]
  [ "$(grep -Fxc "$hint" "$target")" -eq 1 ]
  bash "$doctor" --codex-only
  bash "$uninstall" --codex-only
  [ -L "$target" ]
  [ "$(ssf_file_mode "$HOME/rules")" = 640 ]
  printf 'USER\nno final newline' > "$HOME/expected"
  cmp "$HOME/expected" "$target"
}

@test "用户修改的摘要保留且不叠加第二份，卸载只移除原路径" {
  printf '%s\n%s local\n' "$include" "$hint" > "$target"
  run bash "$install" --codex-only --yes --append
  [ "$status" -eq 0 ]
  [[ "$output" == *"尚未接入"* ]]
  run bash "$doctor" --codex-only
  [ "$status" -eq 1 ]
  [[ "$output" == *"MODIFIED"* ]]
  bash "$uninstall" --codex-only
  [ "$(cat "$target")" = "$hint local" ]
}

@test "Codex override 遮蔽全局入口时安装与诊断提示，不动 override" {
  printf 'custom\n' > "$HOME/.codex/AGENTS.override.md"
  run bash "$install" --codex-only --yes --append
  [ "$status" -eq 0 ]
  [[ "$output" == *"尚未接入"* ]]
  run bash "$doctor" --codex-only
  [ "$status" -eq 1 ]
  [[ "$output" == *AGENTS.override.md* ]]
  [ "$(cat "$HOME/.codex/AGENTS.override.md")" = custom ]
}
