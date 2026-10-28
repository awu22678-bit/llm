import os
import torch
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from transformers import AutoModelForCausalLM, AutoTokenizer
import uvicorn

app = FastAPI()

model_id = "/mnt/e/models/Qwen2.5-7B-Instruct-AWQ"

print(f"Loading tokenizer {model_id}...")
tokenizer = AutoTokenizer.from_pretrained(model_id)

print(f"Loading model {model_id} on GPU...")
# device_map="auto" will perfectly fit the 7B AWQ model into the 8GB VRAM
model = AutoModelForCausalLM.from_pretrained(
    model_id,
    torch_dtype=torch.float16,
    device_map="auto"
)
print("Model loaded successfully!")

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.0
    max_tokens: Optional[int] = 512

@app.post("/v1/chat/completions")
async def chat_completions(req: ChatRequest):
    messages = [{"role": m.role, "content": m.content} for m in req.messages]
    
    prompt = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=req.max_tokens if req.max_tokens else 512,
            temperature=req.temperature if req.temperature and req.temperature > 0 else 0.01,
            do_sample=True if req.temperature and req.temperature > 0 else False,
            pad_token_id=tokenizer.eos_token_id
        )
    
    input_length = inputs.input_ids.shape[1]
    generated_tokens = outputs[0][input_length:]
    output_text = tokenizer.decode(generated_tokens, skip_special_tokens=True)
    
    return {
        "id": "chatcmpl-mock",
        "object": "chat.completion",
        "created": 1234567890,
        "model": req.model,
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": output_text,
            },
            "finish_reason": "stop"
        }],
        "usage": {
            "prompt_tokens": input_length,
            "completion_tokens": len(generated_tokens),
            "total_tokens": input_length + len(generated_tokens)
        }
    }

@app.get("/v1/models")
async def get_models():
    return {
        "object": "list",
        "data": [{"id": "Qwen2.5-7B-Instruct-AWQ", "object": "model", "created": 1234567890, "owned_by": "user"}]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
