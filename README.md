# LLM-translation-validation
Automated differential testing + concurrency bug checking pipeline with LLMs
Works for C to OpenMP.

Some minor bugs are present (WIP), but the artifact is functional.
Working towards replacing differential testing with assertions to 
formal verification techniques.


## Dependencies
0.  Spack        ([Link](https://spack-tutorial.readthedocs.io/en/latest/tutorial_basics.html))
1.  Python3      (spack install python@3.13.2)
2.  CIVL         (U-delaware's model checking tool, see installation below)
3.  Difftastic   (spack install difftastic)
4.  gcc          (with OpenMP support)
5.  torch        (pip3 install torch)
6.  transformers (pip3 instasll transformers)
7.  accelerate   (pip3 install accelerate)
8.  openai       (pip3 install openai)
9.  rich         (pip3 install rich)
10. jdk-17.0.5_8 (spack install openjdk@17.0.5_8)   

Spack isn't needed, but it makes the installation process easy.
## CIVL Download
CIVL can be downloaded [here](https://vsl.cis.udel.edu/lib/sw/civl/current/latest/release/index.html)

After downloading and unpacking, modify the CIVL-trunk_5998/bin/civl file 
to point to the correct .jar file. For example, the /civl script should look like this:

```
#!/bin/sh
java -jar -Duser.home=$HOME -Djava.io.tmpdir=$TMPDIR <ABSLOUTE PATH TO CIVL-trunk (the folder you downloaded and unpacked)>/lib/civl-trunk_5998.jar $@
```

## How to set up the environment (IMPORTANT!)
After installing all the dependencies, users should apply the following commands to setup the pipeline:

```
source <path to spack>/share/spack/setup-env.sh
```
```
spack load python@3.13.2
```
```
spack load difftastic
```
```
spack load openjdk@17.0.5_8
```
```
export DFT_UNSTABLE=yes
export PATH=<path to CIVL-trunk_5998>/bin:$PATH
```

## Python Files
1. tv.py (translates code with an LLM and validates the translated code)
2. local_llm.py (wrapper for loading local LLMs)
3. invariant_handler.py (extracts and manipulates assert() statements)

## Validation
The translation currently supports translation from the C code to OpenMP code by parallelizing for-loops, but can be extended to other OpenMP constructs. The validation mechanisms are:

1. Concurrency bugs are checked by CIVL
2. Semantic equivalence between the sequential and OpenMP is checked with assert()

Specifically, the assertions are generated on both C code and LLM translated OpenMP code
by an LLM. The assertions focus on before entering a loop (pre-condition) and after exiting the loop (post-condition). These pre and post-conditions from both codes are first compiled and executed to check the validity of the assertions. Then, the assertions are switched (i.e., C assertions to OpenMP and OpenMP assertions to C, indepedently) and executed. Once we know that the OpenMP code is free of concurrency bugs (e.g., data race) and the assertions pass, then there is high assurance that the translation is correct.

## Usage with OPENAI API (GPT5-mini)
```
python3 tv.py --input="<input c-file>.c" 
```
The output should be located at gpt5-mini-responses/PAR.c



## Usage with Local LLM
Currently supported local LLMs are "Qwen/Qwen2.5-Coder-32B-Instruct", "Qwen/Qwen3-Next-80B-A3B-Instruct", and "openai/gpt-oss-20b" 

Wrapper class will be updated to support other LLMs.

```
python3 tv.py --input="<input c-file>.c" --llm="<Local LLM Agent of Choice>"
```
The output should be located at "model name"/PAR.c