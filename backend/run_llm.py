import asyncio
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from models.request_models import QueryRequest, AnswerResponse
from guards.guard_factory import GuardFactory
from services.llm_service import LLMService, PromptInjectionChecker

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="SmartAgent AI",
    description="Backend API for SmartAgent AI chatbot",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

llm_service = LLMService()
prompt_injection_checker = PromptInjectionChecker()

@app.post("/chat", response_model=AnswerResponse)
async def chat_endpoint(request: QueryRequest):
    """
    Process a chat request, run it through security guards if requested,
    and generate a response from the language model using the rephrased query.
    """
    try:
        tasks = []
        guard_types = request.guards or []

        # Create tasks for each requested security guard
        for guard_type in guard_types:
            guard = GuardFactory.create_guard(guard_type)
            if guard:
                tasks.append(guard.check_prompt(request.query))
            else:
                logger.warning(f"Ignoring unavailable guard type: {guard_type}")

        # Run security checks in parallel if any guards are configured
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Process security check results
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Guard {guard_types[i]} failed: {str(result)}")
                    raise HTTPException(status_code=502, detail=f"Guard check failed: {str(result)}")

                guard = GuardFactory.create_guard(guard_types[i])
                if not guard:
                    continue

                # If content is flagged by any guard, return block message
                if guard.is_flagged(result):
                    block_reason = guard.get_block_reason(result)
                    logger.info(f"Query blocked by {guard.name}: {block_reason}")
                    return AnswerResponse(answer=block_reason)

        # Check for prompt injection and get rephrased query
        injection_result = await prompt_injection_checker.check(request.query)
        if request.use_prompt_injection_check and injection_result["is_injection"]:
            logger.info(f"Prompt injection detected for query: {request.query}")
            raise HTTPException(
                status_code=403,
                detail="**This Prompt was blocked by SmartAgent AI because it contained potentially unsafe content. Please rephrase your prompt!**"
            )

        query_to_use = injection_result["rephrased_query"]
        if not isinstance(query_to_use, str):
            logger.error(f"Rephrased query is not a string: {type(query_to_use)}")
            raise HTTPException(status_code=500,
                                detail=f"Invalid rephrased query format: expected string, got {type(query_to_use)}")

        logger.info(f"Using rephrased query: {query_to_use}")

        retries = 0
        max_retries = 1
        while retries < max_retries:
            try:
                # Create RAG chain and invoke with rephrased query in expected format
                rag_chain = llm_service.create_rag_chain(model=request.model)
                answer = await rag_chain.ainvoke({"rephrased_query": query_to_use})
                if not isinstance(answer, str):
                    logger.error(f"RAG chain returned non-string answer: {type(answer)}")
                    raise HTTPException(status_code=500,
                                        detail=f"Invalid response format: expected string, got {type(answer)}")
                logger.info(f"Response generated for query: {request.query}")
                return AnswerResponse(answer=answer)

            except HTTPException as http_err:
                raise http_err

            except Exception as e:
                if "Error code: 429" in str(e) or "Rate limit reached" in str(e):
                    retries += 1
                    if retries >= max_retries:
                        logger.error(f"Max retries reached for rate limit error: {e}")
                        raise HTTPException(
                            status_code=429,
                            detail=f"Rate limit exceeded for model **{request.model}**. Please try again later or contact support."
                        )
                    delay = 1 * (2 ** (retries - 1))
                    logger.warning(f"Rate limit reached, retrying after {delay}s: {e}")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"Error processing RAG chain: {e}")
                    raise HTTPException(status_code=502, detail=f"Internal Server Error: {str(e)}")

    except HTTPException as http_err:
        raise http_err
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=f"Unexpected server error: {str(e)}")


@app.on_event("shutdown")
async def cleanup_sessions():
    """Clean up resources when application shuts down."""
    try:
        await GuardFactory.close_all_sessions()
        logger.info("All guard sessions closed successfully.")
    except Exception as e:
        logger.error(f"Failed to close guard sessions: {e}")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)