from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import subprocess
import tempfile
import os
import shutil
from typing import Optional

app = FastAPI(title="Python Code Executor API")

# Enable CORS for Flutter app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your Flutter app's domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CodeExecutionRequest(BaseModel):
    code: str = Field(..., description="Python code to execute")
    timeout: Optional[int] = Field(default=5, description="Execution timeout in seconds", ge=1, le=30)

class CodeExecutionWithInputRequest(BaseModel):
    code: str = Field(..., description="Python code to execute")
    stdin_input: Optional[str] = Field(default="", description="Input to provide via stdin")
    timeout: Optional[int] = Field(default=5, description="Execution timeout in seconds", ge=1, le=30)

class CodeExecutionResponse(BaseModel):
    output: str
    error: str
    execution_time: float
    success: bool

@app.get("/")
async def root():
    return {
        "message": "Python Code Executor API",
        "version": "1.0",
        "endpoints": {
            "/execute": "POST - Execute Python code",
            "/execute-with-input": "POST - Execute Python code with stdin input",
            "/health": "GET - Health check"
        }
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Python Code Executor"}

@app.post("/execute", response_model=CodeExecutionResponse)
async def execute_code(request: CodeExecutionRequest):
    """
    Execute Python code and return output/errors
    
    Security measures implemented:
    - Execution timeout
    - Temporary file isolation
    - No network access (can be enforced with additional containers)
    """
    
    # Create a temporary directory for code execution
    temp_dir = tempfile.mkdtemp()
    temp_file = os.path.join(temp_dir, "code.py")
    
    try:
        # Write code to temporary file
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(request.code)
        
        # Execute the code with timeout
        import time
        start_time = time.time()
        
        process = subprocess.Popen(
            ['python', temp_file],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=temp_dir
        )
        
        try:
            stdout, stderr = process.communicate(timeout=request.timeout)
            execution_time = time.time() - start_time
            
            return CodeExecutionResponse(
                output=stdout if stdout else "",
                error=stderr if stderr else "",
                execution_time=round(execution_time, 3),
                success=process.returncode == 0
            )
            
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            execution_time = time.time() - start_time
            
            return CodeExecutionResponse(
                output="",
                error=f"Execution timed out after {request.timeout} seconds",
                execution_time=round(execution_time, 3),
                success = False
            )
    
    except Exception as e:
        return CodeExecutionResponse(
            output="",
            error=f"Server error: {str(e)}",
            execution_time=0.0,
            success=False
        )
    
    finally:
        # Clean up temporary directory
        try:
            shutil.rmtree(temp_dir)
        except:
            pass

@app.post("/execute-with-input", response_model=CodeExecutionResponse)
async def execute_code_with_input(request: CodeExecutionWithInputRequest):
    """
    Execute Python code with stdin input support
    """
    
    temp_dir = tempfile.mkdtemp()
    temp_file = os.path.join(temp_dir, "code.py")
    
    try:
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(request.code)
        
        import time
        start_time = time.time()
        
        process = subprocess.Popen(
            ['python', temp_file],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.PIPE,
            text=True,
            cwd=temp_dir
        )
        
        try:
            stdout, stderr = process.communicate(
                input=request.stdin_input,
                timeout=request.timeout
            )
            execution_time = time.time() - start_time
            
            return CodeExecutionResponse(
                output=stdout if stdout else "",
                error=stderr if stderr else "",
                execution_time=round(execution_time, 3),
                success=process.returncode == 0
            )
            
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            execution_time = time.time() - start_time
            
            return CodeExecutionResponse(
                output="",
                error=f"Execution timed out after {request.timeout} seconds",
                execution_time=round(execution_time, 3),
                success=False
            )
    
    except Exception as e:
        return CodeExecutionResponse(
            output="",
            error=f"Server error: {str(e)}",
            execution_time=0.0,
            success=False
        )
    
    finally:
        try:
            shutil.rmtree(temp_dir)
        except:
            pass

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)