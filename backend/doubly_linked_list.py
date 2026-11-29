class Node:
    def __init__(self, product_id, quantity):
        self.product_id = product_id
        self.quantity = quantity
        self.previous = None
        self.next = None


class DoublyLinkedList:
    def __init__(self):
        self.head = None
        self.tail = None

    def add(self, product_id, quantity):
        # If the product is already in the cart, add to its quantity.
        current = self.head
        while current:
            if current.product_id == product_id:
                current.quantity += quantity
                return
            current = current.next

        new_node = Node(product_id, quantity)

        if self.head is None:
            self.head = new_node
            self.tail = new_node
        else:
            new_node.previous = self.tail
            self.tail.next = new_node
            self.tail = new_node

    def to_list(self):
        items = []
        current = self.head

        while current:
            items.append({
                "product_id": current.product_id,
                "quantity": current.quantity
            })
            current = current.next

        return items
