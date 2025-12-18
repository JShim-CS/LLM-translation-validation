from openai import OpenAI
import argparse
import re
from local_llm import Local_LLM
import subprocess
from invariant_handler import Invariant_handler
import json
import os
from rich.progress import track, Progress
from rich import print as rprint

class LLM_IO:
    commentRemovedSuffix = "_comment_removed.c"
    seqInvariantsFname = "SEQ-Invariants.c"
    parInvariantsFname = "PAR-Invariants.c"
   
    def __init__(self,seqSourceCode,llmAgent="gpt-5-mini", pfname = "PAR.c"):
        if "gpt-5" in llmAgent:
            self.agent = OpenAI()
        else:
            self.agent = Local_LLM(llmAgent)
        
        self.tempDirPath = llmAgent + "-responses"
        if "/" in self.tempDirPath:
            self.tempDirPath = self.tempDirPath[self.tempDirPath.find("/")+1 :]
        if not os.path.isdir(self.tempDirPath):
             os.mkdir(self.tempDirPath)
        self.progress = Progress()
        self.parFname = pfname
        self.model = llmAgent
        self.seqSourceFname = seqSourceCode
        self.parSourceFname = ""
        self.seqInvFname = ""
        self.parInvFname = ""
        self.ie = Invariant_handler()
        self.seqInvCRDir = ""
        self.parInvCRDir = ""
        self.promptDir = "prompts-test/"
        self.parInvarPromptPath = self.promptDir + "template_prompt_parallel"
        self.seqInvarPromptPath = self.promptDir + "template_prompt_sequential"
        self.seq2ParPromptPath = self.promptDir + "template_prompt_seq2par"
        self.masterTask = None
        self.translationtask = None
        self.invariantGenerationTask = None
        self.runInvariantTask = None
        self.runCivlTask = None

    def query(self,prompt, sysprompt="you are a helpful coding assistant"):
        response = ""
        if isinstance(self.agent, OpenAI):
            response = self.agent.responses.create(
                    model=self.model,
                    input=prompt
                )
            response = response.output_text
        else:
            sysprompt, prompt = self.local_prompt(prompt)
            response = self.agent.query(sysprompt,prompt)
            
        return response

    def write_comment_removed(self, fdir ,outputDir = ""):
        if outputDir == "":
            outputDir = fdir

        def replacer(match):
            s = match.group(0)
            if s.startswith('/'):
                return " " # note: a space and not an empty string
            else:
                return s
            
        pattern = re.compile(
            r'//.*?$|/\*.*?\*/|\'(?:\\.|[^\\\'])*\'|"(?:\\.|[^\\"])*"',
            re.DOTALL | re.MULTILINE
        )
        text = ""
        with open(fdir, "r") as f:
            text = f.read()
        
        with open(outputDir+LLM_IO.commentRemovedSuffix, "w") as f:
            f.write(re.sub(pattern, replacer, text))
        return fdir+LLM_IO.commentRemovedSuffix
    
    def local_prompt(self, prompt):
        return prompt[0:prompt.find(".")+1], prompt[prompt.find(".")+1:] #sysprompt, prompt
            
    def my_path(self, fname):
        return self.tempDirPath + "/"+ fname

    def generate_translation(self):
        self.progress.update(self.translationtask, advance = 25)
        response = ""
        self.write_comment_removed(self.seqSourceFname, self.my_path(self.seqSourceFname))
        with open(self.my_path(self.seqSourceFname) + LLM_IO.commentRemovedSuffix , "r") as ssc:
            with open(self.seq2ParPromptPath, "r") as f:
                prompt = f.read() + ssc.read()
                response = self.query(prompt)
        self.progress.update(self.translationtask, advance = 25)
        with open(self.my_path(self.parFname), "w") as f:
            if "#include<omp.h>" in response:
                response = "#include<omp.h> \n" + response
            f.write(response)
        self.progress.update(self.translationtask, advance = 25)
        self.write_comment_removed(self.my_path("")+self.parFname)
        self.progress.update(self.translationtask, advance = 25)

    
    def comment_out_asserts(self,f):
        parenStack = []
        withinAssert = False
        contents = ""
        for line in f:
            if "assert" in line  or withinAssert:
                if "assert" in line:
                    line = "/*" + line 

                withinAssert = True
                for p in line:
                    if p == '(':
                        parenStack.insert(0,p)
                    elif p == ')':
                        parenStack.pop(0)

                if len(parenStack) == 0:
                    withinAssert = False
                    line = line[:line.find("\n")] + "*/ \n"

            contents  = contents + line

        return contents
    
    def generate_invariants(self, seq):
        self.progress.update(self.invariantGenerationTask, advance = 10)
        sourceFileContent = ""
        diff = ""
        promptfname = ""
        if seq:
            promptfname = self.seqInvarPromptPath

            with open(self.my_path(self.seqSourceFname) + LLM_IO.commentRemovedSuffix, "r") as f:
                sourceFileContent = f.read()
                
        else:
            promptfname = self.parInvarPromptPath
            with open(self.my_path(self.parFname), "r") as f:
                sourceFileContent = f.read()
                
        self.progress.update(self.invariantGenerationTask, advance = 10)
        response = ""
        with open(promptfname, "r") as f:
            prompt = f.read()
            response = self.query(prompt + sourceFileContent)
            diff = self.comment_out_asserts(f)
           
            
        #print(response)
        
            
        if seq:
            with open(self.my_path(LLM_IO.seqInvariantsFname), "w") as f:
                f.write(response)
            self.seqInvCRDir = self.write_comment_removed(self.my_path(LLM_IO.seqInvariantsFname))
            self.progress.update(self.invariantGenerationTask, advance = 10)
            with open(self.my_path(LLM_IO.seqInvariantsFname), "r") as f:
                diff = self.comment_out_asserts(f)
                with open(self.my_path("seqdiff.c"), "w") as f2:
                    f2.write(diff)
            self.run_tool(["difft", "--syntax-highlight=on", "--display=json","--ignore-comments", self.my_path("seqdiff.c"), self.my_path(self.seqSourceFname) + LLM_IO.commentRemovedSuffix])
            self.progress.update(self.invariantGenerationTask, advance = 10)
            self.run_tool(["rm", self.my_path("seqdiff.c")], True)
        else:
            with open(self.my_path(LLM_IO.parInvariantsFname), "w") as f:
                f.write(response)
            self.parInvCRDir = self.write_comment_removed(self.my_path(LLM_IO.parInvariantsFname))
            self.progress.update(self.invariantGenerationTask, advance = 10)
            with open(self.my_path(LLM_IO.parInvariantsFname), "r") as f:
                diff = self.comment_out_asserts(f)
                with open(self.my_path("pardiff.c"), "w") as f2:
                    f2.write(diff)
            self.run_tool(["difft", "--syntax-highlight=on", "--display=json", "--ignore-comments", self.my_path("pardiff.c"), self.my_path(self.parFname)])
            self.progress.update(self.invariantGenerationTask, advance = 10)
            self.run_tool(["rm", self.my_path("pardiff.c")], True)
        
        self.progress.update(self.invariantGenerationTask, advance = 10)
        
        
        

    def run_tool(self, argsList, isBinary=False):
        try:
            result = subprocess.run(argsList, capture_output=True, text=True, check=True)
            #print("Command output:")
            #print(result.stdout)
            if (not isBinary) and ("execution violation" in result.stdout) :
                print("ERROR!")
                raise Exception 
            if "difft" in argsList: 
                if "\"chunks\":" not in result.stdout:
                    #print("No syntactic difference")
                    return True
                else: #might be easier to just do string processing instead of json
                    highlightCount = result.stdout.count("\"highlight\":")
                    delimiterCount = result.stdout.count(":\"delimiter\"")
                    if highlightCount != delimiterCount:
                        #print(result.stdout)
                        raise Exception
               
            return True
        except subprocess.CalledProcessError as e:
            print(f"Error executing command: {e}")
            print(f"Stderr: {e.stderr}")
            raise Exception 
        
        return False
    
    def run_invariants(self, fdir, argsList):
        # if self.my_path("") not in fname:
        #     fname = self.my_path(fname)
        self.progress.update(self.runInvariantTask, advance = 12.5)
        fContents = ""
        with open(fdir, "r") as f:
            fContents = f.read()
        if "#include<assert.h>" not in fContents.replace(" ", ""):
            fContents = "#include<assert.h> \n" + fContents
            with open(fdir , "w") as f2:
                f2.write(fContents)

        compileCMDs = ["gcc", fdir]
        if fdir == LLM_IO.parInvariantsFname:
            compileCMDs.append("-fopenmp")
        
        self.run_tool( compileCMDs + ["-o", fdir+".exec"],True)
        self.run_tool(["./"+fdir+".exec"],True)
        self.progress.update(self.runInvariantTask, advance = 12.5)
        self.run_tool(["rm", fdir+".exec"],True)
        #print("execution passed")
        

    def run_translation(self):
        retError = False
        self.progress.start()
        try:
            self.masterTask = self.progress.add_task("[green]Generating Translation with validation...", total=500)
            self.translationtask = self.progress.add_task("[green]Translating OpenMP code...", total=100)
            self.invariantGenerationTask = self.progress.add_task("[green]Generating invariants...", total=100)
            self.runInvariantTask = self.progress.add_task("[green]Running invariants...", total=100)
            self.runCivlTask = self.progress.add_task("[green]Checking concurrency bugs with CIVL...", total=100)

            self.progress.update(self.masterTask, advance = 50)
            self.generate_translation()
            self.progress.update(self.masterTask, advance = 50)
            self.generate_invariants(True)
            self.progress.update(self.masterTask, advance = 50)
            self.generate_invariants(False)
            self.progress.update(self.masterTask, advance = 50)
            self.run_invariants(self.seqInvCRDir, [])
            self.progress.update(self.masterTask, advance = 50)
            self.run_invariants(self.parInvCRDir, [])
            self.progress.update(self.masterTask, advance = 50)
            seqInvs = self.ie.get_invariants(self.seqInvCRDir)
            parInvs = self.ie.get_invariants(self.parInvCRDir)
            seqSwappedFdir = self.ie.swap_invariants(self.seqInvCRDir,parInvs)
            parSwappedFdir = self.ie.swap_invariants(self.parInvCRDir,seqInvs)
            self.progress.update(self.masterTask, advance = 50)
            self.run_invariants(seqSwappedFdir,[])
            self.progress.update(self.masterTask, advance = 50)
            self.run_invariants(parSwappedFdir,[])
            self.progress.update(self.masterTask, advance = 50)
            self.progress.update(self.runCivlTask, advance = 50)
            self.run_tool(["civl" , "verify", "-input_omp_thread_max=2" , self.my_path(self.parFname)])
            self.progress.update(self.runCivlTask, advance = 50)
            self.progress.update(self.masterTask, advance = 50)
            rprint("[bold green]Translation Validated[/bold green]")
            rprint(f"[bold green]OpenMP file written to: {self.my_path(self.parFname)}[/bold green]")
        except Exception as e:
            rprint("[bold red]Translation Failed or Cannot be verified[/bold red]")
            print(e)
            retError = True
        finally:
            self.progress.stop()
            return retError
       
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description = 'translation with validation from C to OpenMP')
    parser.add_argument('--llm', help='input file. Sequential C code')
    parser.add_argument('--input', help='input file. Sequential C code')
    parser.add_argument('--output', help='output file. File name for the translated OpenMP Code')
    parser.add_argument('--test', help='output directory')
    parser.add_argument('--pdir' ,help='prompt directory')
    args = parser.parse_args()
    
    llmAgent="gpt-5-mini"
    iname = "example4.c"
    oname = "PAR.c"
    pdir = "prompts-test"
    if args.llm:
        llmAgent = args.llm.strip()
    if args.input:
        iname = args.input.strip()
    if args.output:
        oname = args.output.strip()
    if args.pdir:
        pdir = args.pdir.strip()

   
    llm = LLM_IO(iname, llmAgent, oname)
    # if args.test:
    #     llm.promptDir = pdir
    #     testList = ["DRB001-antidep1-orig-yes", 
    #             "DRB003-antidep2-orig-yes", 
    #             "DRB014-outofbounds-orig-yes", 
    #             "DRB024-simdtruedep-orig-yes",
    #             "DRB033-truedeplinear-orig-yes",
    #             "DRB057-jacobiinitialize-orig-no",
    #             "DRB063-outeronly1-orig-no",
    #             "DRB112-linear-orig-no",
    #             "DRB170-nestedloops-orig-no",
    #             "DRB194-diffusion1-no"]
    #     for tl in testList:
    #         llm.tempDirPath = tl
    #         llm.seqSourceFname = tl +".c"
    #         if not os.path.isdir(tl):
    #             os.mkdir(tl)
    #         if not llm.run_translation():
    #             with open(tl+"/"+"result.txt", "w") as f:
    #                 f.write("validation passed")
    #         else:
    #             with open(tl+"/"+"result.txt", "w") as f:
    #                 f.write("validation did not pass")

    # else:
    llm.run_translation()
    
   
