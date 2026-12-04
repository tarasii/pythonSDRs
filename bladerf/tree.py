
class node(object):
    def __init__(self, name, value=None):
        self.name = name
        self.value = value
        self.children = []

    def add(self, name, value=None):    
        new_node = node(name, value)
        self.children.append(new_node)
        return new_node

    def __str__(self):
        def print_node(node, level=0):
            indent = "  " * level
            result = f"{indent}{node.name}{":" if node.children or node.value is not None else ''} {node.value if node.value is not None else ''}\n"
            for child in node.children:
                result += print_node(child, level + 1)
            if node.children and not result.endswith("\n\n"):
                result += "\n"
            return result

        return print_node(self)


if __name__ == "__main__":
    cf_md = node("BladeRF Devices")
    dev0 = cf_md.add("device", 0)
    dev0.add("serial", 1000000)
    usb = dev0.add("USB")
    usb.add("bus", "1")
    usb.add("address", "20")
    dev1 = cf_md.add("device", 1)
    dev1.add("serial", 1000001)
    usb = dev1.add("USB")
    usb.add("bus", "1")
    usb.add("address", "19")

    print(cf_md)
