name: Onewell Autonomous Therapist Agent (8 AM Brief + Media Studio)

on:
  # 1. Runs automatically every morning at 8:00 AM IST (02:30 UTC)
  schedule:
    - cron: '30 2 * * *'
  # 2. Runs on 1-click from your Web App or GitHub Actions tab
  workflow_dispatch:
    inputs:
      topic:
        description: 'Content Topic for 6-Agent Team'
        required: false
        default: 'Why people-pleasing is a nervous system freeze response'
  # 3. Triggered remotely from your Onewell Web App
  repository_dispatch:
    types: [build_content_pack]

permissions:
  contents: read
  issues: write
  models: read

jobs:
  run-agent-team:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Repo
        uses: actions/checkout@v4

      - name: Install FFmpeg, Fonts & Neural Voice Engine
        run: |
          sudo apt-get update && sudo apt-get install -y ffmpeg fonts-dejavu-core
          pip install pillow edge-tts

      - name: Run 6-Agent ContentOS Brain + Render 7 PNGs, MP3 & Reel MP4
        env:
          TOPIC: ${{ github.event.client_payload.topic || github.event.inputs.topic || 'How to set boundaries without guilt' }}
          HANDLE: '@yourtherapyhandle'
          MODELS_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python factory.py

      - name: Package Downloadable Content ZIP (PNGs + MP3 + MP4 + Copy)
        uses: actions/upload-artifact@v4
        with:
          name: ContentOS-Pack-${{ github.run_number }}
          path: output_pack/
          retention-days: 30

      - name: Send Morning Brief & Download Link via GitHub Issue (Auto-Emails You!)
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          TOPIC: ${{ github.event.client_payload.topic || github.event.inputs.topic || 'Daily Morning Brief & Content Pack' }}
        run: |
          BODY=$(cat output_pack/post_copy.txt)
          gh issue create \
            --title "☀️ Onewell Agent Ready (#${{ github.run_number }}): $TOPIC" \
            --body "### 🎬 Your 6-Agent Content Pack is Ready!
          **1-Click Download (.zip with 7 Carousel PNGs + Voiceover MP3 + Captioned Reel MP4):**
          👉 [Open Run #${{ github.run_number }} & Scroll to Artifacts](https://github.com/${{ github.repository }}/actions/runs/${{ github.run_id }})

          ---
          ### 📝 Generated Scripts & Clinical Ethics Audit
          \`\`\`
          $BODY
          \`\`\`
          ---
          ### 🧠 Chief of Staff Morning Checklist
          - [ ] Open your **Onewell Web App** to tap today's 1-Tap WhatsApp Client Reminders
          - [ ] Download the ZIP above & schedule in Meta Business Suite / YouTube Studio
          - [ ] Export signed SOAP notes to your encrypted **Anytype Clinical Vault**"
