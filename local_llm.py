from transformers import AutoTokenizer, AutoModelForCausalLM
from accelerate import infer_auto_device_map

class Local_LLM:
	LLM_LIST = ["Qwen/Qwen2.5-Coder-32B-Instruct", 
				"Qwen/Qwen3-Next-80B-A3B-Instruct",
				"openai/gpt-oss-20b"]

	def __init__(self,llmAgent):
		if llmAgent not in self.LLM_LIST:
			llmAgent = "Qwen/Qwen2.5-Coder-32B-Instruct"
		
		self.MID = llmAgent
		self.tok = AutoTokenizer.from_pretrained(self.MID, use_fast=True)
		self.model = AutoModelForCausalLM.from_pretrained(
			self.MID,
			dtype="auto",          
			device_map="auto",            
			low_cpu_mem_usage=True,       
			offload_state_dict=True,      
		)
		self.messages = None

	def query(self,sysmsg, msg):
		self.messages = [{"role":"system","content":sysmsg}, {"role":"user","content":msg}]
		prompt = self.tok.apply_chat_template(self.messages, tokenize=False, add_generation_prompt=True)
		inputs = self.tok(prompt, return_tensors="pt").to(next(self.model.parameters()).device)
		out = self.model.generate(**inputs, max_new_tokens=262144, do_sample=False)
		print(self.tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
		return self.tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)



