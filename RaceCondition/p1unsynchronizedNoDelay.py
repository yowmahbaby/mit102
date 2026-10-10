"""
Activity 1 - Program 1
Unsynch Implementation without delay

GenAI Assistance
not needed, easy lang naman hahahaha hambugon


Two customer threads compete for one remaining ticket.
No lock and no artificial processing delay are used.
"""

import threading

# Shared resource ini
available_tickets = 1

def book_ticket(customer_name):
    """Attempt to book one ticket without synchronization."""
    global available_tickets

    temp = available_tickets

    if temp > 0:
        available_tickets = temp - 1
        print(f"{customer_name} successfully booked the ticket")
    else:
        print(f"{customer_name} sorry sold out")



def main():
    global available_tickets
    available_tickets = 1

    print("PROGRAM 1: UNSYNCHRONIZED - NO ARTIFICIAL DELAY")
    print(f"Initial available tickets: {available_tickets}")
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

    print(f"Final available tickets: {available_tickets}")

if __name__ == "__main__":
    main()
