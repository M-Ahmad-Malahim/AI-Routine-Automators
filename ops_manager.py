#!/usr/bin/env python3
"""
AI Operations Manager

A robust tool that manages team tasks by ranking them using a weighted scoring algorithm,
assigning tasks to team members based on their skills, and generating a weekly dashboard
to identify potential bottlenecks.
"""

import json
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import argparse


class Priority(Enum):
    """Task priority levels"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class Complexity(Enum):
    """Task complexity levels"""
    TRIVIAL = 1  # 1-2 hours
    EASY = 2      # 3-5 hours
    MODERATE = 3  # 6-10 hours
    COMPLEX = 4   # 11-20 hours
    CHALLENGING = 5  # 20+ hours


@dataclass
class Task:
    """Represents a team task"""
    id: str
    title: str
    description: str
    deadline: datetime
    complexity: Complexity
    priority: Priority
    impact: int  # Impact level from 1-10
    required_skills: List[str]
    assigned_to: Optional[str] = None
    estimated_hours: Optional[int] = None

    def __post_init__(self):
        # Calculate estimated hours based on complexity if not provided
        if self.estimated_hours is None:
            complexity_hours = {
                Complexity.TRIVIAL: 2,
                Complexity.EASY: 5,
                Complexity.MODERATE: 8,
                Complexity.COMPLEX: 15,
                Complexity.CHALLENGING: 25
            }
            self.estimated_hours = complexity_hours.get(self.complexity, 10)


@dataclass
class TeamMember:
    """Represents a team member"""
    id: str
    name: str
    skills: List[str]
    availability_hours: int  # Hours available per week
    current_workload: int = 0  # Hours already assigned


class TaskRanker:
    """Handles task ranking based on weighted scoring algorithm"""

    @staticmethod
    def calculate_score(task: Task) -> float:
        """
        Calculate task score using weighted algorithm: Urgency x Impact
        - Urgency is calculated based on deadline proximity
        - Impact is provided by user
        """
        # Calculate urgency factor (how soon the task is due)
        days_until_deadline = (task.deadline - datetime.now()).days
        if days_until_deadline <= 0:
            urgency = 10.0  # Task is overdue or due today
        elif days_until_deadline <= 3:
            urgency = 9.0
        elif days_until_deadline <= 7:
            urgency = 7.0
        elif days_until_deadline <= 14:
            urgency = 5.0
        elif days_until_deadline <= 30:
            urgency = 3.0
        else:
            urgency = 1.0

        # Priority multiplier
        priority_multiplier = task.priority.value

        # Impact score (1-10)
        impact_score = min(max(task.impact, 1), 10)

        # Calculate final score: Urgency * Priority * Impact
        score = urgency * priority_multiplier * impact_score

        return round(score, 2)


class TaskAssigner:
    """Handles task assignment to team members based on skills"""

    @staticmethod
    def assign_tasks(tasks: List[Task], team: List[TeamMember]) -> List[Task]:
        """
        Assign tasks to team members based on skill matching and availability
        """
        # Sort tasks by score (highest first)
        ranked_tasks = sorted(tasks, key=TaskRanker.calculate_score, reverse=True)

        for task in ranked_tasks:
            # Find the best matching team member
            best_match = TaskAssigner._find_best_match(task, team)
            if best_match:
                task.assigned_to = best_match.name
                best_match.current_workload += task.estimated_hours

        return ranked_tasks

    @staticmethod
    def _find_best_match(task: Task, team: List[TeamMember]) -> Optional[TeamMember]:
        """
        Find the best team member for a given task based on skills and availability
        """
        # Filter members who have required skills and availability
        qualified_members = []
        for member in team:
            # Check if member has all required skills or at least one matching skill
            has_skills = any(skill in member.skills for skill in task.required_skills)
            has_availability = member.current_workload + task.estimated_hours <= member.availability_hours

            if has_skills and has_availability:
                # Calculate skill match score
                skill_match_count = sum(1 for skill in task.required_skills if skill in member.skills)
                skill_match_score = skill_match_count / len(task.required_skills)

                qualified_members.append((member, skill_match_score))

        if not qualified_members:
            # If no one has all required skills, find the one with the best partial match
            best_partial_match = None
            best_score = 0
            for member in team:
                if member.current_workload + task.estimated_hours <= member.availability_hours:
                    skill_match_count = sum(1 for skill in task.required_skills if skill in member.skills)
                    skill_match_score = skill_match_count / len(task.required_skills) if task.required_skills else 0

                    if skill_match_score > best_score:
                        best_score = skill_match_score
                        best_partial_match = member

            return best_partial_match

        # Return the member with the highest skill match score
        return max(qualified_members, key=lambda x: x[1])[0]


class DashboardGenerator:
    """Generates the manager's dashboard showing potential bottlenecks"""

    @staticmethod
    def generate_dashboard(tasks: List[Task], team: List[TeamMember]) -> Dict[str, Any]:
        """
        Generate a weekly dashboard with potential bottlenecks
        """
        dashboard = {
            "report_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "summary": {
                "total_tasks": len(tasks),
                "assigned_tasks": len([t for t in tasks if t.assigned_to]),
                "unassigned_tasks": len([t for t in tasks if not t.assigned_to]),
                "overdue_tasks": len([t for t in tasks if t.deadline < datetime.now()])
            },
            "bottlenecks": DashboardGenerator._identify_bottlenecks(tasks, team),
            "task_distribution": DashboardGenerator._analyze_task_distribution(tasks, team),
            "upcoming_deadlines": DashboardGenerator._get_upcoming_deadlines(tasks),
            "team_workload": DashboardGenerator._analyze_workload(team),
            "top_priority_tasks": [asdict(task) for task in sorted(tasks,
                key=TaskRanker.calculate_score, reverse=True)[:5]]
        }

        return dashboard

    @staticmethod
    def _identify_bottlenecks(tasks: List[Task], team: List[TeamMember]) -> List[Dict[str, Any]]:
        """
        Identify potential bottlenecks in the workflow
        """
        bottlenecks = []

        # Check for unassigned high-priority tasks
        unassigned_high_priority = [t for t in tasks
                                   if not t.assigned_to and t.priority.value >= Priority.HIGH.value]
        if unassigned_high_priority:
            bottlenecks.append({
                "type": "Unassigned High Priority Tasks",
                "description": f"Found {len(unassigned_high_priority)} high priority tasks without assignees",
                "tasks": [t.title for t in unassigned_high_priority]
            })

        # Check for team members with excessive workload
        overloaded_members = [m for m in team if m.current_workload > m.availability_hours * 0.9]
        if overloaded_members:
            bottlenecks.append({
                "type": "Overloaded Team Members",
                "description": f"Found {len(overloaded_members)} team members with excessive workload",
                "members": [f"{m.name} ({m.current_workload}/{m.availability_hours} hours)"
                           for m in overloaded_members]
            })

        # Check for tasks with approaching deadlines and low priority scores
        approaching_deadline_tasks = []
        for task in tasks:
            days_until_deadline = (task.deadline - datetime.now()).days
            if 0 < days_until_deadline <= 3 and TaskRanker.calculate_score(task) < 10:
                approaching_deadline_tasks.append(task)

        if approaching_deadline_tasks:
            bottlenecks.append({
                "type": "Approaching Deadline with Low Priority",
                "description": f"Found {len(approaching_deadline_tasks)} tasks with approaching deadlines but low priority scores",
                "tasks": [t.title for t in approaching_deadline_tasks]
            })

        return bottlenecks

    @staticmethod
    def _analyze_task_distribution(tasks: List[Task], team: List[TeamMember]) -> Dict[str, Any]:
        """
        Analyze how tasks are distributed among team members
        """
        distribution = {}
        for member in team:
            member_tasks = [t for t in tasks if t.assigned_to == member.name]
            distribution[member.name] = {
                "task_count": len(member_tasks),
                "total_hours": sum(t.estimated_hours for t in member_tasks),
                "avg_priority": sum(t.priority.value for t in member_tasks) / len(member_tasks) if member_tasks else 0,
                "avg_complexity": sum(t.complexity.value for t in member_tasks) / len(member_tasks) if member_tasks else 0
            }
        return distribution

    @staticmethod
    def _get_upcoming_deadlines(tasks: List[Task], days: int = 7) -> List[Dict[str, Any]]:
        """
        Get tasks with deadlines in the next 'days' days
        """
        upcoming = []
        cutoff_date = datetime.now() + timedelta(days=days)

        for task in tasks:
            if datetime.now() <= task.deadline <= cutoff_date:
                upcoming.append({
                    "title": task.title,
                    "deadline": task.deadline.strftime("%Y-%m-%d %H:%M"),
                    "assigned_to": task.assigned_to or "Unassigned",
                    "priority": task.priority.name,
                    "score": TaskRanker.calculate_score(task)
                })

        return sorted(upcoming, key=lambda x: x['deadline'])

    @staticmethod
    def _analyze_workload(team: List[TeamMember]) -> List[Dict[str, Any]]:
        """
        Analyze team member workloads
        """
        workloads = []
        for member in team:
            workload_percentage = (member.current_workload / member.availability_hours) * 100 if member.availability_hours > 0 else 0
            status = "Underloaded" if workload_percentage < 50 else "Optimal" if workload_percentage <= 80 else "Overloaded"

            workloads.append({
                "name": member.name,
                "current_workload": member.current_workload,
                "availability": member.availability_hours,
                "workload_percentage": round(workload_percentage, 2),
                "status": status
            })

        return workloads


class AIOpsManager:
    """Main class for the AI Operations Manager"""

    def __init__(self):
        self.tasks: List[Task] = []
        self.team: List[TeamMember] = []

    def add_task(self, task: Task) -> None:
        """Add a task to the manager"""
        self.tasks.append(task)

    def add_team_member(self, member: TeamMember) -> None:
        """Add a team member to the manager"""
        self.team.append(member)

    def load_tasks_from_json(self, file_path: str) -> None:
        """Load tasks from a JSON file"""
        with open(file_path, 'r') as f:
            data = json.load(f)

        for task_data in data.get('tasks', []):
            task = Task(
                id=task_data['id'],
                title=task_data['title'],
                description=task_data['description'],
                deadline=datetime.fromisoformat(task_data['deadline']),
                complexity=Complexity(task_data['complexity']),
                priority=Priority(task_data['priority']),
                impact=task_data['impact'],
                required_skills=task_data['required_skills'],
                assigned_to=task_data.get('assigned_to'),
                estimated_hours=task_data.get('estimated_hours')
            )
            self.add_task(task)

    def load_team_from_json(self, file_path: str) -> None:
        """Load team members from a JSON file"""
        with open(file_path, 'r') as f:
            data = json.load(f)

        for member_data in data.get('team', []):
            member = TeamMember(
                id=member_data['id'],
                name=member_data['name'],
                skills=member_data['skills'],
                availability_hours=member_data['availability_hours'],
                current_workload=member_data.get('current_workload', 0)
            )
            self.add_team_member(member)

    def run_operations(self) -> Dict[str, Any]:
        """
        Run the full operations: rank tasks, assign them, and generate dashboard
        """
        # Assign tasks to team members
        assigned_tasks = TaskAssigner.assign_tasks(self.tasks, self.team)

        # Update self.tasks with assigned tasks
        self.tasks = assigned_tasks

        # Generate dashboard
        dashboard = DashboardGenerator.generate_dashboard(self.tasks, self.team)

        return dashboard

    def save_report(self, dashboard: Dict[str, Any], output_file: str, format: str = 'json') -> None:
        """
        Save the report to a file in JSON or text format
        """
        if format.lower() == 'text':
            self._save_text_report(dashboard, output_file)
        else:  # Default to JSON
            with open(output_file, 'w') as f:
                json.dump(dashboard, f, indent=2, default=str)

    def _save_text_report(self, dashboard: Dict[str, Any], output_file: str) -> None:
        """
        Save the dashboard as a formatted text report
        """
        with open(output_file, 'w') as f:
            f.write("AI OPERATIONS MANAGER - WEEKLY DASHBOARD\n")
            f.write("=" * 60 + "\n")
            f.write(f"Report Date: {dashboard['report_date']}\n\n")

            # Summary
            f.write("SUMMARY\n")
            f.write("-" * 20 + "\n")
            f.write(f"Total Tasks: {dashboard['summary']['total_tasks']}\n")
            f.write(f"Assigned Tasks: {dashboard['summary']['assigned_tasks']}\n")
            f.write(f"Unassigned Tasks: {dashboard['summary']['unassigned_tasks']}\n")
            f.write(f"Overdue Tasks: {dashboard['summary']['overdue_tasks']}\n\n")

            # Bottlenecks
            f.write("POTENTIAL BOTTLENECKS\n")
            f.write("-" * 20 + "\n")
            if dashboard['bottlenecks']:
                for i, bottleneck in enumerate(dashboard['bottlenecks'], 1):
                    f.write(f"{i}. {bottleneck['type']}: {bottleneck['description']}\n")
                    if 'tasks' in bottleneck:
                        for task in bottleneck['tasks']:
                            f.write(f"   - {task}\n")
                    elif 'members' in bottleneck:
                        for member in bottleneck['members']:
                            f.write(f"   - {member}\n")
                    f.write("\n")
            else:
                f.write("No significant bottlenecks detected.\n\n")

            # Upcoming Deadlines
            f.write("UPCOMING DEADLINES (Next 7 Days)\n")
            f.write("-" * 20 + "\n")
            if dashboard['upcoming_deadlines']:
                for item in dashboard['upcoming_deadlines']:
                    f.write(f"- {item['title']} (Due: {item['deadline']}, "
                            f"Priority: {item['priority']}, Score: {item['score']})\n")
            else:
                f.write("No upcoming deadlines in the next 7 days.\n\n")

            # Team Workload
            f.write("TEAM WORKLOAD\n")
            f.write("-" * 20 + "\n")
            for workload in dashboard['team_workload']:
                f.write(f"- {workload['name']}: {workload['workload_percentage']:.1f}% "
                        f"({workload['current_workload']}/{workload['availability']} hours) - {workload['status']}\n")

            f.write("\nTOP PRIORITY TASKS\n")
            f.write("-" * 20 + "\n")
            for i, task in enumerate(dashboard['top_priority_tasks'][:5], 1):
                f.write(f"{i}. {task['title']} (Score: {TaskRanker.calculate_score(Task(**{k: v for k, v in task.items() if k != 'score'}))})\n")


def create_sample_data() -> tuple[List[Task], List[TeamMember]]:
    """
    Create sample data for testing
    """
    # Sample tasks
    tasks = [
        Task(
            id="T001",
            title="Implement User Authentication",
            description="Create secure login and registration system",
            deadline=datetime.now() + timedelta(days=5),
            complexity=Complexity.COMPLEX,
            priority=Priority.HIGH,
            impact=9,
            required_skills=["Python", "Security", "Django"]
        ),
        Task(
            id="T002",
            title="Design Database Schema",
            description="Create efficient database structure for the application",
            deadline=datetime.now() + timedelta(days=3),
            complexity=Complexity.MODERATE,
            priority=Priority.HIGH,
            impact=8,
            required_skills=["SQL", "Database Design"]
        ),
        Task(
            id="T003",
            title="Fix Critical Bug in Payment System",
            description="Resolve issue causing failed transactions",
            deadline=datetime.now() + timedelta(days=1),
            complexity=Complexity.CHALLENGING,
            priority=Priority.CRITICAL,
            impact=10,
            required_skills=["Python", "Payment Systems", "Debugging"]
        ),
        Task(
            id="T004",
            title="Update Documentation",
            description="Refresh API documentation with new endpoints",
            deadline=datetime.now() + timedelta(days=14),
            complexity=Complexity.EASY,
            priority=Priority.LOW,
            impact=5,
            required_skills=["Technical Writing", "API Knowledge"]
        ),
        Task(
            id="T005",
            title="Performance Optimization",
            description="Improve application response time",
            deadline=datetime.now() + timedelta(days=10),
            complexity=Complexity.CHALLENGING,
            priority=Priority.MEDIUM,
            impact=7,
            required_skills=["Performance", "Python", "Caching"]
        )
    ]

    # Sample team members
    team = [
        TeamMember(
            id="M001",
            name="Alice Johnson",
            skills=["Python", "Django", "Security", "Database Design"],
            availability_hours=30
        ),
        TeamMember(
            id="M002",
            name="Bob Smith",
            skills=["Python", "Payment Systems", "Debugging", "Performance"],
            availability_hours=25
        ),
        TeamMember(
            id="M003",
            name="Carol Davis",
            skills=["Technical Writing", "API Knowledge", "SQL", "Database Design"],
            availability_hours=20
        )
    ]

    return tasks, team


def main():
    """
    Main function to run the AI Operations Manager
    """
    parser = argparse.ArgumentParser(description='AI Operations Manager')
    parser.add_argument('--tasks', help='JSON file containing tasks')
    parser.add_argument('--team', help='JSON file containing team members')
    parser.add_argument('--output', default='ops_report.json', help='Output file for the report')
    parser.add_argument('--format', choices=['json', 'text'], default='json', help='Output format')
    parser.add_argument('--sample', action='store_true', help='Use sample data for demonstration')

    args = parser.parse_args()

    ops_manager = AIOpsManager()

    if args.sample:
        tasks, team = create_sample_data()
        for task in tasks:
            ops_manager.add_task(task)
        for member in team:
            ops_manager.add_team_member(member)
    else:
        if args.tasks:
            ops_manager.load_tasks_from_json(args.tasks)
        else:
            print("Error: Please provide a tasks JSON file or use --sample for demonstration")
            sys.exit(1)

        if args.team:
            ops_manager.load_team_from_json(args.team)
        else:
            print("Error: Please provide a team JSON file or use --sample for demonstration")
            sys.exit(1)

    # Run operations
    dashboard = ops_manager.run_operations()

    # Save report
    ops_manager.save_report(dashboard, args.output, args.format)
    print(f"Report generated successfully: {args.output}")

    # Print summary to console
    print("\nSUMMARY:")
    print(f"Total Tasks: {dashboard['summary']['total_tasks']}")
    print(f"Assigned Tasks: {dashboard['summary']['assigned_tasks']}")
    print(f"Unassigned Tasks: {dashboard['summary']['unassigned_tasks']}")
    print(f"Bottlenecks Identified: {len(dashboard['bottlenecks'])}")


if __name__ == "__main__":
    main()