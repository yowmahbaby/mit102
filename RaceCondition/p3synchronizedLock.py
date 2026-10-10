"""
Activity 1 - Program 3

GenAI Assistance
not needed, easy lang naman hahahaha hambugon

Synch using lock

Two customer threads compete for one remaining ticket.
The same artificial processing delay from Program 2 is retained.
A threading.Lock protects the entire read-check-write critical section.
"""

import threading
import time

# Shared resource
available_tickets = 1

# Parehas sa delay sa program 2
PROCESSING_DELAY = 0.10

# Mutualexclusion lock
ticket_lock = threading.Lock()


def book_ticket(customer_name):
    """Attempt to book one ticket while protecting the critical sectio"""
    global available_tickets

    print(f"{customer_name} attempting to enter the critical section")

    # Only one thread can execute the protected block at a time.
    with ticket_lock:
        print(f"{customer_name} acquired the lock")

        temp = available_tickets
        print(f"{customer_name} reads available_tickets = {temp}")

        if temp > 0:
            # hali sa Program 2 
            time.sleep(PROCESSING_DELAY)

            available_tickets = temp - 1
            print(f"{customer_name} successfully booked the ticket")
        else:
            print(f"{customer_name} sorry sold out po")

        print(f"{customer_name} leaving the critical section")

    # matic released na ang Bea-JohnLloyd 



def main():
    global available_tickets
    available_tickets = 1

    print("PROGRAM 3: SYNCHRONIZED - USING A LOCK")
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
