---
name: update-memory
description: Reminds and assists the user in updating the MEMORY.md file with key decisions, milestones, and context to persist knowledge across different sessions.
---

# Update Session Memory

This skill helps persist project knowledge across sessions by updating the `MEMORY.md` file. Use this at the end of a session or after major milestones.

## Steps

1. **Check for existing memory:**
Read the current `MEMORY.md` file in the project root to understand the existing context and format. If it doesn't exist, you will create it.

2. **Extract Key Information:**
Review the recent session log or the current task artifact to extract:
- Key technical decisions made
- Current project milestones achieved
- Important open questions or next steps
- Any new coding conventions or patterns established

3. **Update the MEMORY.md file:**
Append or update the `MEMORY.md` file with the extracted information in a structured format (e.g., using headers for dates or categories).

4. **Summarize for User:**
Report back to the user with a quick summary of what was saved to the memory file.
