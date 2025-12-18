import re
class Invariant_handler:
    def __init__(self):
        pass

    def swap_invariants(self, fdir, inv):
        parenStack = []
        withinAssert = False
        newFileContent = ""
        invIter = iter(inv)
        with open(fdir, "r") as f:
            for line in f:              
                if ("assert" in line and "#include" not in line) or withinAssert:
                    withinAssert = True
                    for c in line:
                        if c == '(':
                            parenStack.insert(0,c)    
                        if c == ')':
                            parenStack.pop(0)
    
                    if len(parenStack) == 0:
                        withinAssert = False
                        newFileContent += next(invIter) + "\n"
                else:
                    newFileContent += line

        with open(fdir + "_invSwapped.c", "w") as f:
            f.write(newFileContent)

        return fdir + "_invSwapped.c"
                    
                         

    def get_invariants(self, fdir):
        invariants = []
        parenStack = []
        withinAssert = False
        singleAssertStatement = ""
        with open(fdir, "r") as f:
            for line in f:              
                line = line.rstrip()
                if ("assert" in line and "#include" not in line) or withinAssert:
                    withinAssert = True
                    singleAssertStatement += line
                    for c in line:
                        if c == '(':
                            parenStack.insert(0,c)    
                        if c == ')':
                            parenStack.pop(0)
    
                    if len(parenStack) == 0:
                        withinAssert = False
                        singleAssertStatement = singleAssertStatement.replace("\\n", "").replace("\\t", "").replace("\\", "")
                        singleAssertStatement = singleAssertStatement.replace("  ", "") # we are not supporting strings so, this is safe
                        invariants.append(singleAssertStatement)
                        singleAssertStatement = ""
        return invariants
    


if __name__ == "__main__":
    ie = Invariant_handler()
    ie.get_invariants()
    print(ie.conditions)