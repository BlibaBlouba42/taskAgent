import psutil
import time
import json
from datetime import datetime
import threading

class TimeBank:
    def __init__(self, storage_file="bank.json"):
        self.storage_file = storage_file
        self.data = self.load_data()

    def load_data(self):
        try:
            with open(self.storage_file, "r") as f:
                return json.load(f)
        except FileNotFoundError:
            return {
                "balance_minutes": 0,
                "tasks": [],
                "gaming_sessions": []
            }

    def add_credit(self, minutes):
        self.data["balance_minutes"] += minutes
        self.save()

    def deduct_credit(self, minutes):
        self.data["balance_minutes"] = max(0, self.data["balance_minutes"] - minutes)
        self.save()

    def get_balance(self):
        return self.data["balance_minutes"]

    def save(self):
        with open(self.storage_file, "w") as f:
            json.dump(self.data, f, indent=2)


class TaskManager:
    def __init__(self, bank):
        self.bank = bank

    def add_task(self, title, reward_minutes):
        task = {
            "id": len(self.bank.data["tasks"]),
            "title": title,
            "reward_minutes": reward_minutes,
            "completed_at": None,
            "status": "pending"
        }
        self.bank.data["tasks"].append(task)
        self.bank.save()
        return task

    def complete_task(self, task_id):
        for task in self.bank.data["tasks"]:
            if task["id"] == task_id and task["status"] == "pending":
                task["status"] = "completed"
                task["completed_at"] = datetime.now().isoformat()
                self.bank.add_credit(task["reward_minutes"])
                print(f"✓ Task completed: {task['title']}")
                print(f"  Earned: {task['reward_minutes']} minutes")
                return True
        return False

    def list_tasks(self):
        print("\n=== AVAILABLE TASKS ===")
        pending = [t for t in self.bank.data["tasks"] if t["status"] == "pending"]
        if pending == []:
            print("No pending tasks!")
        else:
            for task in pending:
                print(f"  ID: {task['id']} | Title: {task['title']} | Reward: {task['reward_minutes']}min")
        
        print("\n=== COMPLETED TASKS ===")
        completed = [t for t in self.bank.data["tasks"] if t["status"] == "completed"]
        if not completed:
            print("No completed tasks yet!")
        else:
            for task in completed:
                print(f"  ✓ {task['title']} | Earned: {task['reward_minutes']} min")

    def delete_task(self, task_id):
        for task in self.bank.data["tasks"]:
            if task["id"] == task_id:
                self.bank.data["tasks"].remove(task)
                self.bank.save()
                return True
        return False


class GameMonitor:
    def __init__(self, target_procs, bank):
        self.target_procs = target_procs
        self.bank = bank
        self.is_running = False
        self.last_deduct_time = 0

    def is_gaming(self):
        try:
            for proc in psutil.process_iter(['name']):
                if proc.info['name'].lower() in [p.lower() for p in self.target_procs]:
                    return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        return False

    def run_loop(self):
        self.is_running = True
        print("Game monitoring started...")
        while self.is_running:
            if self.is_gaming():
                if self.bank.data["balance_minutes"] > 0:
                    self.bank.deduct_credit(1)
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] Gaming detected. -1 min | Balance: {self.bank.get_balance()} min")
                else:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] No gaming time available!")
            
            time.sleep(60)  # Poll every minute

    def stop(self):
        self.is_running = False


class WorkLifeBalanceApp:
    def __init__(self):
        self.bank = TimeBank()
        self.task_manager = TaskManager(self.bank)
        self.game_monitor = None
        self.monitor_thread = None

    def show_menu(self):
        print("\n" + "="*40)
        print("  WORK-LIFE BALANCE SYSTEM")
        print("="*40)
        print(f"Gaming Time Balance: {self.bank.get_balance()} minutes")
        print("-"*40)
        print("1. Add a task")
        print("2. Complete a task")
        print("3. View tasks")
        print("4. Start game monitoring")
        print("5. Stop game monitoring")
        print("6. Delete a task")
        print("0. Exit")
        print("="*40)

    def add_task_prompt(self):
        print("\n--- Add New Task ---")
        title = input("Task title: ").strip()
        try:
            reward = int(input("Reward (minutes): "))
            if reward <= 0:
                print("Reward must be positive!")
                return
            self.task_manager.add_task(title, reward)
            print(f"✓ Task added: {title} ({reward} min)")
        except ValueError:
            print("Invalid reward amount!")

    def complete_task_prompt(self):
        self.task_manager.list_tasks()
        try:
            task_id = int(input("\nEnter task ID to complete (or -1 to cancel): "))
            if task_id == -1:
                return
            if self.task_manager.complete_task(task_id):
                print(f"New balance: {self.bank.get_balance()} minutes")
            else:
                print("Task not found or already completed!")
        except ValueError:
            print("Invalid input!")

    def delete_task_prompt(self):
        self.task_manager.list_tasks()
        try:
            task_id = int(input("\nEnter task ID to delete (or -1 to cancel): "))
            if task_id == -1:
                return
            if self.task_manager.delete_task(task_id):
                print("✓ Task deleted!")
            else:
                print("Task not found!")
        except ValueError:
            print("Invalid input!")

    def start_monitoring(self):
        if self.monitor_thread and self.monitor_thread.is_alive():
            print("Monitoring already running!")
            return
        
        print("\n--- Start Game Monitoring ---")
        games_input = input("Enter game process names (comma-separated, e.g., 'game.exe,discord.exe'): ")
        target_procs = [p.strip() for p in games_input.split(",")]
        
        self.game_monitor = GameMonitor(target_procs, self.bank)
        self.monitor_thread = threading.Thread(target=self.game_monitor.run_loop, daemon=False)
        self.monitor_thread.start()
        print("✓ Monitoring started!")

    def stop_monitoring(self):
        if self.game_monitor:
            self.game_monitor.stop()
            print("✓ Monitoring stopped!")
        else:
            print("No active monitoring!")

    def run(self):
        print("Welcome to Work-Life Balance System!")
        while True:
            self.show_menu()
            choice = input("Choose an option: ").strip()
            
            if choice == "1":
                self.add_task_prompt()
            elif choice == "2":
                self.complete_task_prompt()
            elif choice == "3":
                self.task_manager.list_tasks()
            elif choice == "4":
                self.start_monitoring()
            elif choice == "5":
                self.stop_monitoring()
            elif choice == "6":
                self.delete_task_prompt()
            elif choice == "0":
                print("Goodbye!")
                if self.game_monitor:
                    self.game_monitor.stop()
                break
            else:
                print("Invalid choice!")


if __name__ == "__main__":
    app = WorkLifeBalanceApp()
    app.run()