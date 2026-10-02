"""
MIT102 - Advanced Operating Systems and Networking
Module 4 - Processor Management
Activity 1: CPU Scheduling Algorithms Simulator

Author:
    Roffe R Fajardo

GenAI Assistance
I acknowledge the use of GPT-5.6 Soul developed by OpenAI in the preparation of this activity.
Specific Task Performed: The tool was used for creaking down the solution into simple and understandable topic
Extent of Use: This tool was applied to Round Robin and the logic of FCFS as discuss with the instructor
Verification: I have reviewed, verified and take full editorial responsibility for all content generated or refined by the AI tool in this final submission.


    
This Python program simulates four CPU scheduling algorithms:

    1. First Come, First Served (FCFS)
    2. Shortest Job Next (SJN / non-preemptive SJF)
    3. Round Robin (RR)
    4. Priority Scheduling

The simulator considers process arrival times so processes do not need to
be available in the ready queue at time 0. If no process is ready then the CPU
is represented as IDLE until the next process arrives.

The program reads process information from a file named: "process.txt"

Format has four fields per line:
    ProcessName     BurstTime       ArrivalTime     Priority

Example:
    A 6 13 2
    B 8 2 1
    C 7 10 3
    D 3 4 2
    E 5 0 1

For compatibility with older SJN/SJF sample inputs, a three-field line is also accepted:
    ProcessName     BurstTime       ArrivalTime

But the Priority Scheduling requires every process to have a priority.

Process Name : One uppercase letter A-Z
Burst Time   : CPU execution time in milliseconds and must be > 0 (eto ang isang innovation :))
Arrival Time : Time the process enters the ready queue and must be >= 0 (at eto)
Priority     : Smaller number means higher priority (1 = highest)

Round Robin
The time quantum is entered by the user during program execution.

Scheduling Desciption
----------------------
FCFS - Non-preemptive. The ready process with the earliest arrival time executes first. Ties are resolved using the original order in process.txt.
SJN/SJF - Non-preemptive. Among processes that have already arrived the process with the shortest burst time executes first. Ties are resolved by arrival time, then original input order.
Round Robin - Preemptive. Processes are served in ready-queue order for at most one time quantum per turn. Processes that arrive while a time slice is executing are inserted into the ready queue before the unfinished current process is requeued.
Priority Scheduling - Non-preemptive. Among ready processes the process with the smallest priority number executes first. Ties are resolved by arrival time then original input order.

Computations
    Turnaround Time = Completion Time - Arrival Time
    Waiting Time    = Turnaround Time - Burst Time

The program also computes:
    Average Waiting Time
    Average Turnaround Time

"""

from collections import deque
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional


# data model

@dataclass
class Process:
    """
    Represents one process used by the CPU scheduling simulator
    Attributes:
        name: Process identifier normally one uppercase letter A-Z.
        burst: Total CPU burst time required by the process in milliseconds.
        arrival: Time at which the process enters the ready queue in milliseconds.
        priority: Priority value used by Priority Scheduling. A smaller integer represents a higher priority.
        index: Original position of the process in process.txt.
        remaining: CPU burst time still required. Primarily used by Round Robin.
        completion: Time at which the process finishes execution.
    """
    name: str
    burst: int
    arrival: int
    priority: Optional[int]
    index: int
    remaining: int = 0
    completion: Optional[int] = None

    def __post_init__(self):
        # intial entire burst sa puon
        if self.remaining == 0:
            self.remaining = self.burst

# tuple ini ang entry (process_name, start_time, end_time)
TimelineEntry = tuple[str, int, int]

# part na need i validate ang input
def load_processes(filename: str = "process.txt") -> list[Process]:
    
    """
    Read process information from a text file.
    Supported line formats:
        A 6 13 2    
        A 6 13
    Blank lines and lines beginning with # are ignored.
    Returns:
        A list of Process objects.
    Kung may error ini maluwas:
        FileNotFoundError:
            If process.txt cannot be found.
        ValueError:
            If a line has an invalid format or may invalid values.
    """
    path = Path(filename)

    if not path.exists():
        raise FileNotFoundError(
            f'Input file "{filename}" was not found\n'
            "Ikaag mo ang process.txt sa same folder kang Python program!"
        )

    processes: list[Process] = []
    used_names: set[str] = set()

    for line_number, raw_line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.strip()

        # empty lines and comment will be ignor
        if not line or line.startswith("#"):
            continue

        parts = line.split()

        if len(parts) not in (3, 4):
            raise ValueError(
                f"Line {line_number}: expected 3 or 4 fields, "
                f"but found {len(parts)}."
            )

        name = parts[0]

        if len(name) != 1 or not name.isalpha() or not name.isupper():
            raise ValueError(
                f"Line {line_number}: process name must be one uppercase "
                "letter from A to Z."
            )

        if name in used_names:
            raise ValueError(
                f"Line {line_number}: duplicate process name '{name}'."
            )

        try:
            burst = int(parts[1])
            arrival = int(parts[2])
            priority = int(parts[3]) if len(parts) == 4 else None
        except ValueError as exc:
            raise ValueError(
                f"Line {line_number}: burst time, arrival time and priority "
                "must be integers."
            ) from exc

        if burst <= 0:
            raise ValueError(
                f"Line {line_number}: burst time must be greater than 0."
            )

        if arrival < 0:
            raise ValueError(
                f"Line {line_number}: arrival time cannot be negative."
            )

        if priority is not None and priority < 0:
            raise ValueError(
                f"Line {line_number}: priority cannot be negative."
            )

        processes.append(
            Process(
                name=name,
                burst=burst,
                arrival=arrival,
                priority=priority,
                index=len(processes),
            )
        )
        used_names.add(name)

    if not processes:
        raise ValueError("process.txt does not contain any valid processes")

    return processes


def fresh_copy(processes: list[Process]) -> list[Process]:
    """
    Return a clean copy of the process list.

    Each scheduling algorithm must begin from the same original data.
    It resets remaining burst time and completion time.
    """
    return [
        replace(p, remaining=p.burst, completion=None)
        for p in processes
    ]


# Timeline============================================================================

def add_timeline_entry(
    timeline: list[TimelineEntry],
    name: str,
    start: int,
    end: int
) -> None:
    """
    Add an execution interval to the timeline.

    """
    if start == end:
        return

    if timeline and timeline[-1][0] == name and timeline[-1][2] == start:
        previous_name, previous_start, _ = timeline[-1]
        timeline[-1] = (previous_name, previous_start, end)
    else:
        timeline.append((name, start, end))


# Algorithm 1: FIRST COME, FIRST SERVED (FCFS)

def schedule_fcfs(
    original_processes: list[Process]
) -> tuple[list[Process], list[TimelineEntry]]:
    """
    Simulate First Come, First Served schedualing.\

    FCFS is non-preemptive. Processes execute according to arrival time.
    If two processes arrive at the same time atheir original input order is
    used as the tie-breaker.

    Returns:
        (completed_processes, execution_timeline)
    """

    processes = fresh_copy(original_processes)

    # Sort once because FCFS order depends only on arrival/input order
    ordered = sorted(processes, key=lambda p: (p.arrival, p.index))

    time = 0
    timeline: list[TimelineEntry] = []

    for process in ordered:
        # If the next process has not yet arrived the CPU remains idle.
        if time < process.arrival:
            add_timeline_entry(timeline, "IDLE", time, process.arrival)
            time = process.arrival

        start = time
        time += process.burst
        process.remaining = 0
        process.completion = time

        add_timeline_entry(timeline, process.name, start, time)

    return processes, timeline


# Algorithm 2: SHORTEST JOB NEXT (SJN / NON-PREEMPTIVE SJF)

def schedule_sjn(
    original_processes: list[Process]
) -> tuple[list[Process], list[TimelineEntry]]:
    """
    Simulate Shortest Job Next scheduling.
    SJN is the non-preemptive form of Shortest Job First (SJF).
    At every scheduling decision:
    1. Find all unfinished processes that have already arrived.
    2. Select the process with the shortest CPU burst
    3. Run that process until completion

    Tie-breaking order:
        burst time to arrival time to original input order
    """
    processes = fresh_copy(original_processes)
    unfinished = processes.copy()

    time = 0
    timeline: list[TimelineEntry] = []

    while unfinished:
        ready = [p for p in unfinished if p.arrival <= time]

        # No process is currently ready advance time to the next arrival.
        if not ready:
            next_arrival = min(p.arrival for p in unfinished)
            add_timeline_entry(timeline, "IDLE", time, next_arrival)
            time = next_arrival
            continue

        selected = min(
            ready,
            key=lambda p: (p.burst, p.arrival, p.index)
        )

        start = time
        time += selected.burst
        selected.remaining = 0
        selected.completion = time

        add_timeline_entry(timeline, selected.name, start, time)
        unfinished.remove(selected)

    return processes, timeline

# Algorithm 3: ROUND ROBIN (RR)

def schedule_round_robin(
    original_processes: list[Process],
    quantum: int
) -> tuple[list[Process], list[TimelineEntry]]:
    """
    Simulate Round Robin scheduling.
    Round Robin is preemptive.
    Each ready process receives the CPU for:
        min(time_quantum, remaining_burst_time)

    If the process is not finished after its time slice it is placed at the
    back of the ready queue.

    Processes that arrive while the current process is executing are added to
    the ready queue before the current unfinished process is requeued.
    """
    if quantum <= 0:
        raise ValueError("Time quantum must be greater than 0.")

    processes = fresh_copy(original_processes)

    # Arrival order 
    arrival_order = sorted(
        processes,
        key=lambda p: (p.arrival, p.index)
    )

    ready_queue: deque[Process] = deque()
    timeline: list[TimelineEntry] = []

    time = 0
    next_arrival_index = 0
    completed_count = 0

    def enqueue_arrivals(up_to_time: int) -> None:
        """
        Add all processes that have arrived on or before up totime to the ready queue.
        """
        nonlocal next_arrival_index

        while (
            next_arrival_index < len(arrival_order)
            and arrival_order[next_arrival_index].arrival <= up_to_time
        ):
            ready_queue.append(arrival_order[next_arrival_index])
            next_arrival_index += 1

    while completed_count < len(processes):
        enqueue_arrivals(time)

        # If the queue is empty lukso sa next process arrival
        if not ready_queue:
            next_time = arrival_order[next_arrival_index].arrival
            add_timeline_entry(timeline, "IDLE", time, next_time)
            time = next_time
            enqueue_arrivals(time)

        current = ready_queue.popleft()

        start = time
        execution_time = min(quantum, current.remaining)

        time += execution_time
        current.remaining -= execution_time

        add_timeline_entry(timeline, current.name, start, time)

        # Processes that arrived during the slice enter the queue first
        enqueue_arrivals(time)

        if current.remaining > 0:
            # Current process still needs CPU time so place it at the back
            ready_queue.append(current)
        else:
            # Process has finished
            current.completion = time
            completed_count += 1

    return processes, timeline


# Algorithm 4: PRIORITY SCHEDULING

def schedule_priority(
    original_processes: list[Process]
) -> tuple[list[Process], list[TimelineEntry]]:
    """
    Simulate non-preemptive Priority Scheduling.
    Assumption:
        Smaller priority number = higher priority.
        priority 1 is higher than priority 2

    At every scheduling decision:
    1. Find all unfinished processes that have already arrived.
    2. Select the ready process with the highest priority.
    3. Run it until completion.
    Tie-breaking order:
        priority to arrival time to original input order
    """

    if any(p.priority is None for p in original_processes):
        raise ValueError(
            "Priority Scheduling requires a priority value for every process\n"
            "Use four fields per line in process.txt:\n"
            "ProcessName    BurstTime      ArrivalTime  Priority"
        )

    processes = fresh_copy(original_processes)
    unfinished = processes.copy()

    time = 0
    timeline: list[TimelineEntry] = []

    while unfinished:
        ready = [p for p in unfinished if p.arrival <= time]

        if not ready:
            next_arrival = min(p.arrival for p in unfinished)
            add_timeline_entry(timeline, "IDLE", time, next_arrival)
            time = next_arrival
            continue

        selected = min(
            ready,
            key=lambda p: (p.priority, p.arrival, p.index)
        )

        start = time
        time += selected.burst
        selected.remaining = 0
        selected.completion = time

        add_timeline_entry(timeline, selected.name, start, time)
        unfinished.remove(selected)

    return processes, timeline


# calculations

def calculate_metrics(processes: list[Process]) -> list[dict]:
    """
    Calculate completion, waiting, and turnaround statistics.
    Formulas:
        Turnaround Time = Completion Time - Arrival Time
        Waiting Time    = Turnaround Time - Burst Time
    Returns: A list of dictionaries one for each process.
    """
    metrics = []

    for process in sorted(processes, key=lambda p: p.index):
        if process.completion is None:
            raise RuntimeError(
                f"Process {process.name} has no completion time"
            )

        turnaround = process.completion - process.arrival
        waiting = turnaround - process.burst

        metrics.append({
            "name": process.name,
            "arrival": process.arrival,
            "burst": process.burst,
            "priority": process.priority,
            "completion": process.completion,
            "waiting": waiting,
            "turnaround": turnaround,
        })

    return metrics


# Output

def display_timeline(timeline: list[TimelineEntry]) -> None:
    """
    Display the execution sequence in a compact Gantt-style format.
    """
    print("\nExecution Sequence:")
    print(
        " -> ".join(
            f"[{start}-{end}: {name}]"
            for name, start, end in timeline
        )
    )


def display_results(
    algorithm_name: str,
    completed_processes: list[Process],
    timeline: list[TimelineEntry]
) -> None:
    """
    Display scheduling results and summary statistics for one algorithm
    """
    metrics = calculate_metrics(completed_processes)

    print("\n" + "=" * 84)
    print(algorithm_name.center(84))
    print("=" * 84)

    display_timeline(timeline)

    print("\nScheduling Statistics:")
    print(
        f"{'Proc':<8}"
        f"{'Arrival':>10}"
        f"{'Burst':>10}"
        f"{'Priority':>12}"
        f"{'Complete':>12}"
        f"{'Waiting':>12}"
        f"{'Turnaround':>12}"
    )
    print("-" * 84)

    for item in metrics:
        priority_text = (
            "-" if item["priority"] is None
            else str(item["priority"])
        )

        print(
            f"{item['name']:<8}"
            f"{item['arrival']:>10}"
            f"{item['burst']:>10}"
            f"{priority_text:>12}"
            f"{item['completion']:>12}"
            f"{item['waiting']:>12}"
            f"{item['turnaround']:>12}"
        )

    print("-" * 84)

    average_waiting = sum(m["waiting"] for m in metrics) / len(metrics)
    average_turnaround = (
        sum(m["turnaround"] for m in metrics) / len(metrics)
    )

    print(f"Average Waiting Time   : {average_waiting:.3f} ms")
    print(f"Average Turnaround Time: {average_turnaround:.3f} ms")
    print("=" * 84)


def display_loaded_processes(processes: list[Process]) -> None:
    """
    Display the data successfully loaded from process.txt.
    """
    print("\nProcesses loaded from process.txt:")
    print(
        f"{'Proc':<8}"
        f"{'Burst':>10}"
        f"{'Arrival':>10}"
        f"{'Priority':>12}"
    )
    print("-" * 40)

    for process in processes:
        priority_text = (
            "-" if process.priority is None
            else str(process.priority)
        )

        print(
            f"{process.name:<8}"
            f"{process.burst:>10}"
            f"{process.arrival:>10}"
            f"{priority_text:>12}"
        )


# meron ba kayong menu!!!

def get_time_quantum() -> int:
    """
    Ask the user for a valid positive Round Robin time quantum.
    """
    while True:
        try:
            quantum = int(
                input("\nEnter Round Robin time quantum (ms): ").strip()
            )

            if quantum <= 0:
                print("Time quantum must be greater than 0.")
                continue

            return quantum

        except ValueError:
            print("Please enter a valid integer.")


def run_selected_algorithm(
    choice: str,
    processes: list[Process]
) -> None:
    """
    Execute the scheduling algorithm chosen by the user.
    """
    if choice == "1":
        completed, timeline = schedule_fcfs(processes)
        display_results(
            "FIRST COME, FIRST SERVED (FCFS)",
            completed,
            timeline
        )

    elif choice == "2":
        completed, timeline = schedule_sjn(processes)
        display_results(
            "SHORTEST JOB NEXT (SJN / SJF)",
            completed,
            timeline
        )

    elif choice == "3":
        quantum = get_time_quantum()
        completed, timeline = schedule_round_robin(processes, quantum)
        display_results(
            f"ROUND ROBIN (RR) - QUANTUM = {quantum} ms",
            completed,
            timeline
        )

    elif choice == "4":
        completed, timeline = schedule_priority(processes)
        display_results(
            "PRIORITY SCHEDULING (NON-PREEMPTIVE)",
            completed,
            timeline
        )

    elif choice == "5":
        # Run all algorithms using the same original process data.
        completed, timeline = schedule_fcfs(processes)
        display_results(
            "FIRST COME, FIRST SERVED (FCFS)",
            completed,
            timeline
        )

        completed, timeline = schedule_sjn(processes)
        display_results(
            "SHORTEST JOB NEXT (SJN / SJF)",
            completed,
            timeline
        )

        quantum = get_time_quantum()
        completed, timeline = schedule_round_robin(processes, quantum)
        display_results(
            f"ROUND ROBIN (RR) - QUANTUM = {quantum} ms",
            completed,
            timeline
        )

        completed, timeline = schedule_priority(processes)
        display_results(
            "PRIORITY SCHEDULING (NON-PREEMPTIVE)",
            completed,
            timeline
        )


def print_menu() -> None:
    """
    Display the main selection menu.
    """
    print("\n")
    print("\n" + "=" * 62)
    print("CPU SCHEDULING ALGORITHMS SIMULATOR".center(62))
    print("=" * 62)

    print("1. First Come, First Served (FCFS)")
    print("2. Shortest Job Next (SJN / SJF)")
    print("3. Round Robin")
    print("4. Priority Scheduling")
    print("5. Run All Algorithms")
    print("0. Exit")
    print("=" * 62)


def main() -> None:
    """
    Main program entry point.

    Program flow:
    1. Read and validate process.txt.
    2. Display the loaded processes.
    3. Repeatedly show the algorithm menu.
    4. Execute the selected scheduling algorithm.
    5. Stop when the user selects Exit.
    """
    try:
        processes = load_processes("process.txt")
    except (FileNotFoundError, ValueError) as error:
        print("\nERROR:")
        print(error)
        return

    print("\nProcess file loaded successfully.")
    display_loaded_processes(processes)

    while True:
        print_menu()
        choice = input("Select an option: ").strip()

        if choice == "0":
            print("\nCPU Scheduling Simulator exit")
            break

        if choice not in {"1", "2", "3", "4", "5"}:
            print("\nInvalid ngani!!!0 to 5 lang")
            continue

        try:
            run_selected_algorithm(choice, processes)
        except ValueError as error:
            print(f"\nERROR: {error}")


# This condition ensures that main() runs only when this file is executed
# directly. It prevents the menu from starting automatically if the module is
# imported into another Python program for testing. Another new innovation :)
if __name__ == "__main__":
    main()