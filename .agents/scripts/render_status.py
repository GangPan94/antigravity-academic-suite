#!/usr/bin/env python3
import os
import sys
import json
import re
from datetime import datetime

def find_project_root():
    cwd = os.getcwd()
    while True:
        if os.path.exists(os.path.join(cwd, "co-math-config.json")):
            return cwd
        parent = os.path.dirname(cwd)
        if parent == cwd:
            return None
        cwd = parent

def get_research_question(project_root):
    goals_path = os.path.join(project_root, "goals.md")
    if not os.path.exists(goals_path):
        return "No goals.md found."
    
    try:
        with open(goals_path, "r") as f:
            content = f.read()
        
        # Look for Research Question section
        match = re.search(r"#+\s+Research\s+Question\s*\n+([^#\n][^\n]*)+", content, re.IGNORECASE)
        if match:
            return match.group(0).split("\n", 1)[1].strip()
        
        # Fallback: first non-heading block
        for line in content.split("\n"):
            line = line.strip()
            if line and not line.startswith("#"):
                return line
    except Exception:
        pass
    return "Unknown research question."

def get_goals(project_root):
    goals_path = os.path.join(project_root, "goals.md")
    if not os.path.exists(goals_path):
        return []
    
    goals = []
    try:
        with open(goals_path, "r") as f:
            lines = f.readlines()
        
        in_goals_section = False
        for line in lines:
            line_strip = line.strip()
            if re.match(r"#+\s+Goals", line_strip, re.IGNORECASE):
                in_goals_section = True
                continue
            if in_goals_section and line_strip.startswith("#"):
                break
            
            if in_goals_section and line_strip:
                # Match items like "- [ ] G1 ...", "- G1 ...", or "G1 ..."
                match = re.search(r"(?:-\s*(?:\[[ x]\])?\s*)?(G\d+\s+.*)", line_strip, re.IGNORECASE)
                if match:
                    goals.append(match.group(1))
    except Exception:
        pass
    return goals

def get_decisions(project_root):
    decisions_path = os.path.join(project_root, "decisions.md")
    if not os.path.exists(decisions_path):
        return []
    
    decisions = []
    try:
        with open(decisions_path, "r") as f:
            lines = f.readlines()
        
        for line in lines:
            line_strip = line.strip()
            # Match dates like "2026-05-12" at the start
            match = re.match(r"(?:-\s*)?(\d{4}-\d{2}-\d{2}\s+.*)", line_strip)
            if match:
                decisions.append(match.group(1))
    except Exception:
        pass
    return decisions

def get_unproven_count(project_root):
    paper_path = os.path.join(project_root, "paper.tex")
    if not os.path.exists(paper_path):
        return 0
    
    try:
        with open(paper_path, "r") as f:
            content = f.read()
        return len(re.findall(r"\\unproven\b", content))
    except Exception:
        return 0

def main():
    project_root = find_project_root()
    if not project_root:
        print("not inside a co-math project")
        return 0
    
    # Read config
    config_path = os.path.join(project_root, "co-math-config.json")
    try:
        with open(config_path, "r") as f:
            config = json.load(f)
    except Exception:
        config = {}
    
    project_name = config.get("project", os.path.basename(project_root))
    created = config.get("created", "unknown")
    strict_mode = "ON" if config.get("strict_mode", True) else "OFF"
    paper_format = config.get("paper_format", "latex")
    
    print(f"Project: {project_name}")
    print(f"Created: {created}  |  Strict mode: {strict_mode}  |  Paper format: {paper_format}\n")
    
    # Research Question
    print("Research question:")
    print(f"  {get_research_question(project_root)}\n")
    
    # Goals
    goals = get_goals(project_root)
    # Check if goals are approved
    decisions = get_decisions(project_root)
    goals_approved = "NO"
    for dec in decisions:
        if "approve" in dec.lower() and "goal" in dec.lower():
            goals_approved = "YES"
            break
            
    print(f"Goals (approved: {goals_approved})")
    if goals:
        for goal in goals[:5]:
            print(f"  {goal}")
    else:
        print("  None listed.")
    print("")
    
    # Workstreams
    workstreams_dir = os.path.join(project_root, "workstreams")
    workstreams = []
    pending_reviews = []
    
    # Try reading from registry first
    registry_path = os.path.join(project_root, ".co-math", "workstream-registry.json")
    registry = {}
    if os.path.exists(registry_path):
        try:
            with open(registry_path, "r") as f:
                registry = json.load(f)
        except Exception:
            pass
            
    if os.path.isdir(workstreams_dir):
        for ws_name in sorted(os.listdir(workstreams_dir)):
            ws_path = os.path.join(workstreams_dir, ws_name)
            if not os.path.isdir(ws_path):
                continue
            
            # Read status
            status_file = os.path.join(ws_path, "status.md")
            status = "PLANNED"
            last_update = "-"
            if os.path.exists(status_file):
                try:
                    with open(status_file, "r") as sf:
                        status = sf.read().strip().upper()
                    mtime = os.path.getmtime(status_file)
                    last_update = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d")
                except Exception:
                    pass
            
            # Parse target goal and agent
            goal_tag = "-"
            agent = "-"
            instructions_file = os.path.join(ws_path, "instructions.md")
            if os.path.exists(instructions_file):
                try:
                    with open(instructions_file, "r") as inf:
                        inst_content = inf.read()
                    # Look for G1, G2, etc.
                    g_match = re.search(r"\b(G\d+)\b", inst_content)
                    if g_match:
                        goal_tag = g_match.group(1)
                    # Look for agent name
                    a_match = re.search(r"agent:\s*([a-zA-Z0-9_-]+)", inst_content, re.IGNORECASE)
                    if a_match:
                        agent = a_match.group(1)
                except Exception:
                    pass
            
            # Fallback to registry info
            if registry and "workstreams" in registry:
                for reg_ws in registry["workstreams"]:
                    if reg_ws.get("id") in ws_name:
                        if agent == "-":
                            agent = reg_ws.get("agent", "-")
                        if goal_tag == "-":
                            goal_tag = reg_ws.get("goal", "-")
            
            workstreams.append({
                "name": ws_name,
                "goal": goal_tag,
                "status": status,
                "agent": agent,
                "last_update": last_update
            })
            
            if "REVIEW" in status:
                pending_reviews.append(ws_name)
                
    print("Workstreams                         status      agent              last update")
    if workstreams:
        for ws in workstreams:
            # Format output columns nicely
            name_str = ws["name"][:28]
            goal_str = f"[{ws['goal']}]"[:6]
            status_str = ws["status"][:10]
            agent_str = ws["agent"][:18]
            update_str = ws["last_update"][:10]
            
            attn = "  <-- needs attention" if "BLOCKED" in status_str else ""
            print(f"  {name_str:<26} {goal_str:<6} {status_str:<11} {agent_str:<18} {update_str}{attn}")
    else:
        print("  No workstreams created yet.")
    print("")
    
    # Pending Reviews
    print("Pending reviews")
    if pending_reviews:
        for pr in pending_reviews:
            print(f"  {pr}  -- in review by paper-reviewer")
    else:
        print("  None")
    print("")
    
    # Open obligations
    unproven = get_unproven_count(project_root)
    print("Open obligations in paper.tex")
    if unproven > 0:
        print(f"  {unproven} \\unproven blocks (see appendix A)")
    else:
        print("  None")
    print("")
    
    # Recent decisions
    print("Recent decisions (last 3)")
    if decisions:
        for dec in decisions[:3]:
            print(f"  {dec}")
    else:
        print("  None recorded.")
    print("")
    
    # Failed explorations
    failed_dir = os.path.join(project_root, "failed-explorations")
    failed_count = 0
    if os.path.isdir(failed_dir):
        failed_count = len([x for x in os.listdir(failed_dir) if not x.startswith(".")])
    
    print(f"Failed explorations: {failed_count} (see failed-explorations/)")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
