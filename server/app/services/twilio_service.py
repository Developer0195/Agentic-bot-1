from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather
from app.config import ACCOUNT_SID, AUTH_TOKEN, FROM_NUMBER
from app.services.crew_service import crew_service
from typing import Optional, Dict
import uuid

client = Client(ACCOUNT_SID, AUTH_TOKEN)

# Store active call sessions
call_sessions: Dict[str, dict] = {}


class TwilioService:
    """Enhanced Twilio service with conversational AI capabilities"""
    
    @staticmethod
    def make_intelligent_call(
        phone: str,
        name: str,
        purpose: Optional[str] = None,
        webhook_url: Optional[str] = None
    ):
        """
        Initiate an intelligent conversational call
        
        Args:
            phone: Phone number to call
            name: Name of the person being called
            purpose: Purpose of the call
            webhook_url: URL for TwiML handling (must be publicly accessible)
        """
        session_id = str(uuid.uuid4())
        
        # Store session info
        call_sessions[session_id] = {
            "name": name,
            "phone": phone,
            "purpose": purpose,
            "conversation_history": []
        }
        
        if webhook_url:
            # Use webhook for interactive conversation
            call = client.calls.create(
                to=f"+{phone}",
                from_=FROM_NUMBER,
                url=f"{webhook_url}/voice/initial?session_id={session_id}&name={name}",
                status_callback=f"{webhook_url}/voice/status",
                status_callback_event=["completed", "answered"]
            )
        else:
            # Use simple TwiML for greeting only
            greeting = crew_service.generate_greeting(name, purpose)
            call = client.calls.create(
                to=f"+{phone}",
                from_=FROM_NUMBER,
                twiml=f"<Response><Say>{greeting}</Say></Response>"
            )
        
        return {
            "call_sid": call.sid,
            "session_id": session_id,
            "status": call.status
        }
    
    @staticmethod
    def generate_initial_twiml(session_id: str, name: str) -> str:
        """Generate initial TwiML with greeting and gather input"""
        response = VoiceResponse()
        
        # Generate greeting using CrewAI
        session = call_sessions.get(session_id, {})
        purpose = session.get("purpose")
        greeting = crew_service.generate_greeting(name, purpose)
        
        response.say(greeting)
        
        # Gather user input
        gather = Gather(
            input='speech',
            timeout=3,
            action=f'/voice/process?session_id={session_id}',
            method='POST',
            speech_timeout='auto'
        )
        gather.say("How can I help you today?")
        response.append(gather)
        
        # If no input, say goodbye
        response.say("I didn't receive any input. Goodbye!")
        
        return str(response)
    
    @staticmethod
    def process_speech_input(
        session_id: str,
        speech_result: str,
        confidence: float = 0.0
    ) -> str:
        """Process speech input and generate conversational response"""
        response = VoiceResponse()
        
        session = call_sessions.get(session_id)
        if not session:
            response.say("Sorry, I encountered an error. Goodbye!")
            return str(response)
        
        name = session["name"]
        conversation_history = session.get("conversation_history", [])
        
        # Add user input to history
        conversation_history.append({"role": "user", "content": speech_result})
        
        # Check for end phrases
        end_phrases = ["goodbye", "bye", "hang up", "end call", "that's all"]
        if any(phrase in speech_result.lower() for phrase in end_phrases):
            ending = crew_service.handle_call_end(name)
            response.say(ending)
            response.hangup()
            return str(response)
        
        # Generate intelligent response using CrewAI
        try:
            ai_response = crew_service.process_conversation_turn(
                user_input=speech_result,
                caller_name=name,
                session_id=session_id,
                conversation_history=conversation_history
            )
            
            # Add AI response to history
            conversation_history.append({"role": "assistant", "content": ai_response})
            session["conversation_history"] = conversation_history
            
            response.say(ai_response)
            
            # Continue gathering input
            gather = Gather(
                input='speech',
                timeout=3,
                action=f'/voice/process?session_id={session_id}',
                method='POST',
                speech_timeout='auto'
            )
            gather.say("Is there anything else I can help you with?")
            response.append(gather)
            
            # If no response, end call
            ending = crew_service.handle_call_end(name, "no response")
            response.say(ending)
            
        except Exception as e:
            print(f"Error processing conversation: {e}")
            response.say("I apologize, I'm having trouble understanding. Let me transfer you to support.")
            response.hangup()
        
        return str(response)
    
    @staticmethod
    def handle_call_status(call_sid: str, call_status: str):
        """Handle call status updates"""
        print(f"Call {call_sid} status: {call_status}")
        
        # Clean up session when call completes
        if call_status in ["completed", "failed", "busy", "no-answer"]:
            # Find and remove session
            for session_id, session in list(call_sessions.items()):
                if session.get("call_sid") == call_sid:
                    del call_sessions[session_id]
                    break
    
    @staticmethod
    def get_call_details(call_sid: str):
        """Get details of a specific call"""
        call = client.calls(call_sid).fetch()
        return {
            "sid": call.sid,
            "status": call.status,
            "duration": call.duration,
            "from": call.from_,
            "to": call.to,
            "price": call.price
        }


# Global instance
twilio_service = TwilioService()