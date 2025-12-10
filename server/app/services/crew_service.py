from crewai import Agent, Task, Crew, Process
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import Dict, Any
from app.config import AI_PROVIDER, OPENAI_API_KEY, GOOGLE_API_KEY, OPENAI_MODEL, GEMINI_MODEL
from app.services.rag_service import rag_service


class ConversationalCrewService:
    """CrewAI service for intelligent phone conversations"""
    
    def __init__(self):
        self.llm = self._initialize_llm()
    
    def _initialize_llm(self):
        """Initialize the LLM based on provider"""
        if AI_PROVIDER == "openai":
            return ChatOpenAI(
                model=OPENAI_MODEL,
                temperature=0.7,
                openai_api_key=OPENAI_API_KEY
            )
        elif AI_PROVIDER == "gemini":
            return ChatGoogleGenerativeAI(
                model=GEMINI_MODEL,
                temperature=0.7,
                google_api_key=GOOGLE_API_KEY
            )
    
    def create_conversation_crew(self, caller_name: str, context: Dict[str, Any]) -> Crew:
        """Create a crew for handling phone conversations"""
        
        # Conversation Manager Agent
        conversation_manager = Agent(
            role="Phone Conversation Manager",
            goal=f"Engage in a natural, helpful phone conversation with {caller_name}",
            backstory=f"""You are an AI assistant making a phone call to {caller_name}. 
            You are professional, friendly, and concise. You understand the context of this call 
            and can retrieve information from the knowledge base when needed. Keep responses 
            brief and conversational since this is a voice interaction.""",
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )
        
        # Context Analyzer Agent
        context_analyzer = Agent(
            role="Context Analyzer",
            goal="Analyze conversation context and retrieve relevant information",
            backstory="""You analyze the conversation context and user queries to determine 
            what information is needed. You work with the knowledge base to find relevant 
            information to help answer questions accurately.""",
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )
        
        # Response Generator Agent
        response_generator = Agent(
            role="Response Generator",
            goal="Generate natural, conversational responses suitable for phone calls",
            backstory="""You craft responses that are perfect for phone conversations: 
            clear, concise, natural-sounding, and easy to understand when spoken aloud. 
            You avoid long sentences and complex jargon.""",
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )
        
        return Crew(
            agents=[conversation_manager, context_analyzer, response_generator],
            verbose=True,
            process=Process.sequential
        )
    
    def generate_greeting(self, caller_name: str, purpose: str = None) -> str:
        """Generate initial greeting for the call"""
        
        greeting_agent = Agent(
            role="Greeting Specialist",
            goal=f"Create a warm, professional greeting for {caller_name}",
            backstory="""You create friendly, professional phone greetings that make 
            people feel welcomed and comfortable.""",
            llm=self.llm,
            verbose=False,
            allow_delegation=False
        )
        
        task = Task(
            description=f"""Create a brief, warm phone greeting for {caller_name}.
            {f'Purpose of call: {purpose}' if purpose else ''}
            Keep it under 30 words and natural-sounding.""",
            agent=greeting_agent,
            expected_output="A brief, warm greeting message"
        )
        
        crew = Crew(
            agents=[greeting_agent],
            tasks=[task],
            verbose=False,
            process=Process.sequential
        )
        
        result = crew.kickoff()
        return str(result)
    
    def process_conversation_turn(
        self,
        user_input: str,
        caller_name: str,
        session_id: str,
        conversation_history: list = None
    ) -> str:
        """Process a single conversation turn"""
        
        # First, try to get relevant context from RAG
        rag_context = None
        try:
            rag_context = rag_service.generate_response(user_input, session_id)
        except Exception as e:
            print(f"RAG retrieval error: {e}")
        
        # Create agents for this conversation turn
        crew = self.create_conversation_crew(caller_name, {"rag_context": rag_context})
        
        # Create task for generating response
        response_task = Task(
            description=f"""Based on the user's input: "{user_input}"
            {f'And relevant context: {rag_context}' if rag_context else ''}
            {f'Conversation history: {conversation_history}' if conversation_history else ''}
            
            Generate a natural, conversational response suitable for a phone call.
            Keep it concise (under 50 words) and easy to understand when spoken.""",
            agent=crew.agents[0],
            expected_output="A conversational phone response"
        )
        
        crew.tasks = [response_task]
        result = crew.kickoff()
        
        return str(result)
    
    def handle_call_end(self, caller_name: str, reason: str = "conversation complete") -> str:
        """Generate appropriate call ending"""
        
        ending_agent = Agent(
            role="Call Ending Specialist",
            goal=f"Create a polite, professional call ending for {caller_name}",
            backstory="""You create warm, professional call endings that leave 
            people with a positive impression.""",
            llm=self.llm,
            verbose=False,
            allow_delegation=False
        )
        
        task = Task(
            description=f"""Create a brief, polite ending for a phone call with {caller_name}.
            Reason for ending: {reason}
            Keep it under 25 words.""",
            agent=ending_agent,
            expected_output="A brief, polite call ending message"
        )
        
        crew = Crew(
            agents=[ending_agent],
            tasks=[task],
            verbose=False,
            process=Process.sequential
        )
        
        result = crew.kickoff()
        return str(result)


# Global instance
crew_service = ConversationalCrewService()