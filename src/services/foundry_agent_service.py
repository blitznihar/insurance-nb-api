from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from azure.ai.projects.models import (
    ThreadRun,
    RunStatus,
    MessageRole,
)
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import asyncio
import logging
from ..config import get_settings

logger = logging.getLogger(__name__)


class FoundryAgentService:
    """Azure AI Foundry agent service for underwriting conversations"""
    
    def __init__(self):
        self.settings = get_settings()
        # Initialize client with Managed Identity or DefaultAzureCredential
        self.credential = DefaultAzureCredential()
        self.client = AIProjectClient.from_connection_string(
            conn_str=self.settings.foundry_project_connection_string,
            credential=self.credential
        )
        self.agent_id = self.settings.foundry_agent_id
    
    async def create_thread(self) -> str:
        """Create a new conversation thread"""
        try:
            thread = await asyncio.to_thread(
                self.client.agents.create_thread
            )
            logger.info(f"Created thread: {thread.id}")
            return thread.id
        except Exception as e:
            logger.error(f"Failed to create thread: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception)
    )
    async def send_message_and_run(
        self, 
        thread_id: str, 
        message: str,
        max_wait_seconds: int = 30
    ) -> str:
        """
        Send message to agent and wait for response with retry logic
        
        Args:
            thread_id: Thread ID
            message: User message
            max_wait_seconds: Maximum wait time for agent response
            
        Returns:
            Assistant's response text
        """
        try:
            # Add user message to thread
            await asyncio.to_thread(
                self.client.agents.create_message,
                thread_id=thread_id,
                role=MessageRole.USER,
                content=message
            )
            
            # Create and run
            run = await asyncio.to_thread(
                self.client.agents.create_and_process_run,
                thread_id=thread_id,
                assistant_id=self.agent_id
            )
            
            # Poll for completion
            start_time = asyncio.get_event_loop().time()
            while True:
                run = await asyncio.to_thread(
                    self.client.agents.get_run,
                    thread_id=thread_id,
                    run_id=run.id
                )
                
                if run.status == RunStatus.COMPLETED:
                    break
                elif run.status in [RunStatus.FAILED, RunStatus.CANCELLED, RunStatus.EXPIRED]:
                    logger.error(f"Run failed with status: {run.status}")
                    raise RuntimeError(f"Agent run failed: {run.status}")
                
                # Check timeout
                if asyncio.get_event_loop().time() - start_time > max_wait_seconds:
                    logger.error("Agent response timeout")
                    raise TimeoutError("Agent did not respond in time")
                
                await asyncio.sleep(1)
            
            # Retrieve latest assistant message
            messages = await asyncio.to_thread(
                self.client.agents.list_messages,
                thread_id=thread_id
            )
            
            # Find the latest assistant message
            for msg in messages.data:
                if msg.role == MessageRole.ASSISTANT:
                    # Extract text content
                    if msg.content and len(msg.content) > 0:
                        content_item = msg.content[0]
                        if hasattr(content_item, 'text') and hasattr(content_item.text, 'value'):
                            return content_item.text.value
            
            logger.warning("No assistant response found")
            return "I apologize, but I couldn't generate a response. Please try again."
            
        except TimeoutError:
            logger.error("Timeout waiting for agent response")
            raise
        except Exception as e:
            logger.error(f"Error in send_message_and_run: {e}")
            raise
    
    async def get_final_decision(self, thread_id: str) -> dict:
        """
        Request final decision from agent
        
        Returns structured JSON with decision, tier, multiplier, etc.
        """
        try:
            final_prompt = (
                "Based on our conversation, please provide the final underwriting decision. "
                "Output ONLY valid JSON with no additional text."
            )
            
            response_text = await self.send_message_and_run(
                thread_id=thread_id,
                message=final_prompt,
                max_wait_seconds=45
            )
            
            # Parse JSON response
            import json
            # Strip markdown code fences if present
            cleaned = response_text.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()
            
            decision_data = json.loads(cleaned)
            
            # Validate required fields
            required_fields = ["decision", "tier", "premium_multiplier", "explanation", "top_factors"]
            for field in required_fields:
                if field not in decision_data:
                    raise ValueError(f"Missing required field in agent response: {field}")
            
            return decision_data
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse agent JSON response: {e}")
            logger.error(f"Raw response: {response_text}")
            raise ValueError("Agent did not return valid JSON")
        except Exception as e:
            logger.error(f"Error getting final decision: {e}")
            raise


# Global instance
foundry_service = FoundryAgentService()