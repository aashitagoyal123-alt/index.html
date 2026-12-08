#!/usr/bin/env bash
# Install your own skills where agents look for them. Nothing here leaves your laptop.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HERMES="${HOME}/.hermes/skills"
CLAUDE="${HOME}/.claude/skills"

echo "Installing PsychTales skills from ${ROOT}/ai/skills"

install_to () {
  local dest="$1"
  mkdir -p "$dest"
  for dir in "${ROOT}"/ai/skills/*/; do
    name="$(basename "$dir")"
    rm -rf "${dest:?}/${name}"
    cp -r "$dir" "${dest}/${name}"
    echo "  ✓ ${name} -> ${dest}/${name}"
  done
}

install_to "$HERMES"
if [ -d "${HOME}/.claude" ]; then install_to "$CLAUDE"; fi

cat <<'TXT'

Your skills are installed. Before any third-party skill goes near your laptop:

  uv tool install --python 3.13 git+https://github.com/NVIDIA/skillspector.git
  skillspector scan <skill-repo-or-folder> --no-llm

A skill is instructions your agent obeys with your permissions. Scan it like you would
read the code of anything that asks for your keys.
 Now the three optional packs, in order of usefulness:

  npx skills add addyosmani/agent-skills     # /spec /plan /build /test /review — use this to build with me
  npx skills add mattpocock/skills           # only if you are writing code
  npx skills add expo/skills                 # only if the phone app becomes native

And the two local tools, when you want the laptop to work while you are away:

  curl -fsSL https://opencode.ai/install | bash   # free coding agent, works with free models
  npm i -g t3@latest                              # drive the laptop from your phone

Read ai/ROUTER.md and paste its prompt into whatever you talk to.
TXT
