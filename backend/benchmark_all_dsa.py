
import time
import tracemalloc

from algorithms import merge_sort, binary_search_prefix
from doubly_linked_list import DoublyLinkedList
from order_queue import OrderQueue


TEST_SIZES = [5, 10, 20, 30, 40]
REPETITIONS = 500


def measure_time(operation):
    total = 0

    for _ in range(REPETITIONS):
        start = time.perf_counter()
        operation()
        end = time.perf_counter()

        total += end - start

    return total / REPETITIONS


def measure_memory(operation):
    tracemalloc.start()

    operation()

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return peak / 1024


def make_products(n):
    return [
        {
            "product_id": i,
            "product_name": f"Product {i:05d}",
            "price": 100 + i
        }
        for i in range(n)
    ]


def run_benchmark():
    print("\n======================================")
    print(" AUTO GEAR SYSTEM - DSA BENCHMARK")
    print("======================================")

    for n in TEST_SIZES:

        products = make_products(n)

        print(f"\n========== N = {n} ==========")

        # 1. MERGE SORT
        def test_merge_sort():
            merge_sort(
                products,
                key=lambda item: item["product_name"].lower()
            )

        merge_time = measure_time(test_merge_sort)
        merge_memory = measure_memory(test_merge_sort)

        print("\n[MERGE SORT]")
        print(f"Execution Time: {merge_time:.8f} seconds")
        print(f"Peak Memory: {merge_memory:.4f} KB")

        # 2. BINARY SEARCH
        sorted_products = merge_sort(
            products,
            key=lambda item: item["product_name"].lower()
        )

        search_text = f"product {n - 1:05d}"

        def test_binary_search():
            binary_search_prefix(sorted_products, search_text)

        search_time = measure_time(test_binary_search)
        search_memory = measure_memory(test_binary_search)

        print("\n[BINARY SEARCH]")
        print(f"Execution Time: {search_time:.8f} seconds")
        print(f"Peak Memory: {search_memory:.4f} KB")

        # 3. DOUBLY LINKED LIST
        def test_linked_list():
            cart = DoublyLinkedList()

            for i in range(n):
                cart.add(i, 1)

        dll_time = measure_time(test_linked_list)
        dll_memory = measure_memory(test_linked_list)

        print("\n[DOUBLY LINKED LIST]")
        print(f"Execution Time: {dll_time:.8f} seconds")
        print(f"Peak Memory: {dll_memory:.4f} KB")

        # 4. QUEUE ENQUEUE
        def test_enqueue():
            queue = OrderQueue()

            for i in range(n):
                queue.enqueue({"order_id": i})

        enqueue_time = measure_time(test_enqueue)
        enqueue_memory = measure_memory(test_enqueue)

        print("\n[QUEUE ENQUEUE]")
        print(f"Execution Time: {enqueue_time:.8f} seconds")
        print(f"Peak Memory: {enqueue_memory:.4f} KB")

        # 5. QUEUE DEQUEUE
        def test_dequeue():
            queue = OrderQueue()

            for i in range(n):
                queue.enqueue({"order_id": i})

            for _ in range(n):
                queue.dequeue()

        dequeue_time = measure_time(test_dequeue)
        dequeue_memory = measure_memory(test_dequeue)

        print("\n[QUEUE DEQUEUE]")
        print(f"Execution Time: {dequeue_time:.8f} seconds")
        print(f"Peak Memory: {dequeue_memory:.4f} KB")

        print("\n--------------------------------------")


if __name__ == "__main__":
    run_benchmark()