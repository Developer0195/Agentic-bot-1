from fastapi import APIRouter, Form, Request, HTTPException
from fastapi.responses import Response
from typing import Optional
from app.services.twilio_service import twilio_service
from app.services.rag_service import rag_service
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["calls"])


class CallRequest(BaseModel):
    phone: str
    name: str
    purpose: Optional[str] = None
    webhook_url: Optional[str] = None


class KnowledgeBaseRequest(BaseModel):
    documents: list[str]


@router.post("/make-call")
async def make_call(request: CallRequest):
    """
    Initiate an intelligent conversational call
    
    For interactive conversations, provide webhook_url (must be publicly accessible via ngrok/similar)
    """
    try:
        result = twilio_service.make_intelligent_call(
            phone=request.phone,
            name=request.name,
            purpose=request.purpose,
            webhook_url=request.webhook_url
        )
        return {
            "success": True,
            "message": f"Call initiated to {request.name}",
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/voice/initial")
async def voice_initial(
    request: Request,
    session_id: str,
    name: str
):
    """
    Initial TwiML response with greeting
    This endpoint must be publicly accessible (use ngrok for local development)
    """
    try:
        twiml = twilio_service.generate_initial_twiml(session_id, name)
        return Response(content=twiml, media_type="application/xml")
    except Exception as e:
        print(f"Error in voice_initial: {e}")
        return Response(
            content='<Response><Say>Sorry, an error occurred.</Say></Response>',
            media_type="application/xml"
        )


@router.post("/voice/process")
async def voice_process(
    request: Request,
    session_id: str,
    SpeechResult: Optional[str] = Form(None),
    Confidence: Optional[float] = Form(0.0)
):
    """
    Process speech input and generate response
    This endpoint must be publicly accessible (use ngrok for local development)
    """
    try:
        if not SpeechResult:
            twiml = '<Response><Say>I did not hear anything. Goodbye!</Say></Response>'
            return Response(content=twiml, media_type="application/xml")
        
        twiml = twilio_service.process_speech_input(
            session_id=session_id,
            speech_result=SpeechResult,
            confidence=Confidence
        )
        return Response(content=twiml, media_type="application/xml")
    except Exception as e:
        print(f"Error in voice_process: {e}")
        return Response(
            content='<Response><Say>Sorry, an error occurred. Goodbye!</Say></Response>',
            media_type="application/xml"
        )


@router.post("/voice/status")
async def voice_status(
    CallSid: str = Form(...),
    CallStatus: str = Form(...)
):
    """Handle call status callbacks"""
    try:
        twilio_service.handle_call_status(CallSid, CallStatus)
        return {"status": "received"}
    except Exception as e:
        print(f"Error in voice_status: {e}")
        return {"status": "error", "message": str(e)}


@router.get("/call/{call_sid}")
async def get_call_details(call_sid: str):
    """Get details of a specific call"""
    try:
        details = twilio_service.get_call_details(call_sid)
        return {
            "success": True,
            "data": details
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/knowledge-base/add")
async def add_to_knowledge_base(request: KnowledgeBaseRequest):
    """
    Add documents to the knowledge base for RAG
    
    Example:
    {
        "documents": [
            "Our company offers 24/7 customer support.",
            "We provide free shipping on orders over $50.",
            "Our return policy is 30 days no questions asked."
        ]
    }
    """
    try:
        rag_service.add_documents(request.documents)
        return {
            "success": True,
            "message": f"Added {len(request.documents)} documents to knowledge base"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "AI Calling Agent"
    }