"""
Activity 1 - Program 2
Unsynch Implementation with delay

GenAI Assistance
not needed, easy lang naman hahahaha hambugon

Two customer threads compete for one remaining ticket.
A short delay is inserted after reading the shared variable.
No lock or other synchronization mechanism is used.
"""

import threading
import time

# Shared resource ini
available_tickets = 1

# Artificial processing delay (buntis)
PROCESSING_DELAY = 0.10



def book_ticket(customer_name):
    """Attempt to book one ticket without synchronization."""
    global available_tickets

    temp = available_tickets
    print(f"{customer_name} reads available_tickets = {temp}")

    if temp > 0:
        # delay (buntis) 
        time.sleep(PROCESSING_DELAY)

        available_tickets = temp - 1
        print(f"{customer_name} successfully booked ")
    else:
        print(f"{customer_name} sold out nganii")


def main():
    global available_tickets
    available_tickets = 1

    print("PROGRAM 2: UNSYNCHRONIZED - WITH ARTIFICIAL DELAY")
    print(f"Initial available tickets: {available_tickets}")
    print(f"Processing delay: {PROCESSING_DELAY} second(s)")
    print()

    customer1 = threading.Thread(
        target=book_ticket,
        args=("Customer 1",),
        name="Customer-1-Thread"
    )
    customer2 = threading.Thread(
        target=book_ticket,
        args=("Customer 2",),
        name="Customer-2-Thread"
    )

    customer1.start()
    customer2.start()

    customer1.join()
    customer2.join()

    print()
    print(f"Final available tickets: {available_tickets}")


if __name__ == "__main__":
    main()
