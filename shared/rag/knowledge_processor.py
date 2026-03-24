#!/usr/bin/env python3
"""
Shared Knowledge Processor
Handles PDF uploads and knowledge base population for all tiers.
This is a shared service independent of voice agent tiers.
"""

import asyncio
import logging
import os
from typing import Dict, List, Any, Optional
from pathlib import Path
import PyPDF2
import google.generativeai as genai
from datetime import datetime

from ..database import client_manager
from ..models.client import ClientKnowledgeBase

logger = logging.getLogger(__name__)

class SharedKnowledgeProcessor:
    """Shared knowledge processor for PDF uploads and knowledge base population."""
    
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        if not self.gemini_api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        # Configure Gemini
        genai.configure(api_key=self.gemini_api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
    async def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text content from PDF file."""
        try:
            text_content = ""
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text_content += page.extract_text() + "\n"
            
            logger.info(f"✅ Extracted {len(text_content)} characters from PDF")
            return text_content.strip()
            
        except Exception as e:
            logger.error(f"❌ Error extracting text from PDF: {e}")
            raise
    
    async def generate_tier1_summary(self, content: str, company_name: str) -> Dict[str, Any]:
        """Generate Tier 1 quick summary using Gemini."""
        try:
            prompt = f"""
            You are an AI assistant helping to create a concise business summary for {company_name}.
            
            Please analyze the following business content and create a structured summary that includes:
            
            1. Company Overview (2-3 sentences)
            2. Key Products/Services (bullet points)
            3. Target Market (1 sentence)
            4. Value Proposition (1-2 sentences)
            
            Keep the total summary under 200 words. Make it conversational and sales-friendly.
            
            Business Content:
            {content[:4000]}  # Limit content to avoid token limits
            
            Format your response as a clean, structured summary without markdown.
            """
            
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt
            )
            
            summary = response.text.strip()
            
            # Create structured summary data
            summary_data = {
                "title": f"Client Quick Summary - {company_name}",
                "content": summary,
                "content_type": "quick_summary",
                "tags": ["summary", "overview", "quick", "auto-generated"],
                "priority": 1,
                "generated_at": datetime.now().isoformat()
            }
            
            logger.info(f"✅ Generated Tier 1 summary for {company_name}")
            return summary_data
            
        except Exception as e:
            logger.error(f"❌ Error generating summary: {e}")
            raise
    
    async def generate_tier2_knowledge(self, content: str, company_name: str) -> List[Dict[str, Any]]:
        """Generate Tier 2 detailed knowledge entries using Gemini."""
        try:
            # Split content into chunks for processing
            content_chunks = self._split_content(content, max_chunk_size=3000)
            
            knowledge_entries = []
            
            # Generate company overview
            company_prompt = f"""
            Based on this business content for {company_name}, create a comprehensive company overview.
            Include: company description, mission, key strengths, and business model.
            Keep it professional and informative.
            
            Content: {content_chunks[0]}
            """
            
            company_response = await asyncio.to_thread(
                self.model.generate_content,
                company_prompt
            )
            
            knowledge_entries.append({
                "title": f"Company Overview - {company_name}",
                "content": company_response.text.strip(),
                "content_type": "company",
                "tags": ["company", "overview", "auto-generated"],
                "priority": 2
            })
            
            # Generate product/service information
            products_prompt = f"""
            Based on this business content for {company_name}, create a detailed product/service portfolio.
            Include: main offerings, features, benefits, and use cases.
            Format as a structured list with descriptions.
            
            Content: {content_chunks[0] if len(content_chunks) > 0 else content}
            """
            
            products_response = await asyncio.to_thread(
                self.model.generate_content,
                products_prompt
            )
            
            knowledge_entries.append({
                "title": f"Product Portfolio - {company_name}",
                "content": products_response.text.strip(),
                "content_type": "product",
                "tags": ["products", "services", "auto-generated"],
                "priority": 3
            })
            
            # Generate FAQ section
            faq_prompt = f"""
            Based on this business content for {company_name}, generate 5-7 frequently asked questions and answers.
            Focus on common customer inquiries about products, services, implementation, and support.
            Format as Q&A pairs.
            
            Content: {content_chunks[0] if len(content_chunks) > 0 else content}
            """
            
            faq_response = await asyncio.to_thread(
                self.model.generate_content,
                faq_prompt
            )
            
            knowledge_entries.append({
                "title": f"Frequently Asked Questions - {company_name}",
                "content": faq_response.text.strip(),
                "content_type": "faq",
                "tags": ["FAQ", "auto-generated"],
                "priority": 4
            })
            
            # Generate industry insights if content allows
            if len(content) > 2000:
                industry_prompt = f"""
                Based on this business content for {company_name}, identify industry trends and insights.
                Include: market position, competitive landscape, industry challenges, and opportunities.
                Keep it relevant and actionable.
                
                Content: {content_chunks[0] if len(content_chunks) > 0 else content}
                """
                
                industry_response = await asyncio.to_thread(
                    self.model.generate_content,
                    industry_prompt
                )
                
                knowledge_entries.append({
                    "title": f"Industry Insights - {company_name}",
                    "content": industry_response.text.strip(),
                    "content_type": "industry",
                    "tags": ["industry", "trends", "auto-generated"],
                    "priority": 5
                })
            
            logger.info(f"✅ Generated {len(knowledge_entries)} Tier 2 knowledge entries for {company_name}")
            return knowledge_entries
            
        except Exception as e:
            logger.error(f"❌ Error generating Tier 2 knowledge: {e}")
            raise
    
    def _split_content(self, content: str, max_chunk_size: int = 3000) -> List[str]:
        """Split content into manageable chunks for processing."""
        chunks = []
        current_chunk = ""
        
        sentences = content.split('. ')
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) < max_chunk_size:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    async def process_pdf_for_client(
        self, 
        pdf_path: str, 
        company_name: str,
        client_id: str
    ) -> Dict[str, Any]:
        """Complete PDF processing pipeline for a client."""
        try:
            logger.info(f"🚀 Starting PDF processing for {company_name}")
            
            # Extract text from PDF
            content = await self.extract_text_from_pdf(pdf_path)
            
            # Generate Tier 1 summary
            tier1_summary = await self.generate_tier1_summary(content, company_name)
            
            # Generate Tier 2 knowledge entries
            tier2_entries = await self.generate_tier2_knowledge(content, company_name)
            
            # Store original content for reference
            original_content = {
                "title": f"Original Document Content - {company_name}",
                "content": content,
                "content_type": "original",
                "tags": ["original", "document", "full-content"],
                "priority": 6
            }
            
            # Combine all entries
            all_entries = [tier1_summary] + tier2_entries + [original_content]
            
            result = {
                "client_id": client_id,
                "company_name": company_name,
                "tier1_summary": tier1_summary,
                "tier2_entries": tier2_entries,
                "original_content": original_content,
                "total_entries": len(all_entries),
                "processing_time": datetime.now().isoformat()
            }
            
            logger.info(f"✅ PDF processing completed for {company_name}")
            return result
            
        except Exception as e:
            logger.error(f"❌ PDF processing failed for {company_name}: {e}")
            raise

# Utility functions for easy usage
async def process_client_pdf(pdf_path: str, company_name: str, client_id: str) -> Dict[str, Any]:
    """Process a PDF for a client and return structured knowledge."""
    processor = SharedKnowledgeProcessor()
    try:
        result = await processor.process_pdf_for_client(pdf_path, company_name, client_id)
        return result
    finally:
        # Cleanup if needed
        pass

async def upload_pdf_and_populate_knowledge(
    pdf_path: str, 
    company_name: str, 
    client_id: str
) -> Dict[str, Any]:
    """Upload PDF and populate knowledge base for a client."""
    try:
        logger.info(f"📚 Processing PDF for {company_name}")
        
        # Process PDF using Gemini
        processing_result = await process_client_pdf(pdf_path, company_name, client_id)
        
        # Initialize client manager
        client_mgr = client_manager
        await client_mgr.initialize()
        
        # Store all knowledge entries in database
        stored_entries = []
        
        # Store Tier 1 summary
        tier1_entry = await client_mgr.add_knowledge_entry(
            client_id=client_id,
            knowledge_data=processing_result["tier1_summary"]
        )
        stored_entries.append(tier1_entry)
        logger.info(f"✅ Stored Tier 1 summary for {company_name}")
        
        # Store Tier 2 entries
        for entry_data in processing_result["tier2_entries"]:
            entry = await client_mgr.add_knowledge_entry(
                client_id=client_id,
                knowledge_data=entry_data
            )
            stored_entries.append(entry)
        
        logger.info(f"✅ Stored {len(processing_result['tier2_entries'])} Tier 2 entries for {company_name}")
        
        # Store original content
        original_entry = await client_mgr.add_knowledge_entry(
            client_id=client_id,
            knowledge_data=processing_result["original_content"]
        )
        stored_entries.append(original_entry)
        
        result = {
            "success": True,
            "company_name": company_name,
            "client_id": client_id,
            "tier1_summary": processing_result["tier1_summary"]["content"],
            "total_entries_stored": len(stored_entries),
            "stored_entries": stored_entries,
            "processing_time": processing_result["processing_time"]
        }
        
        logger.info(f"🎉 PDF processing and storage completed for {company_name}")
        return result
        
    except Exception as e:
        logger.error(f"❌ PDF processing failed for {company_name}: {e}")
        return {
            "success": False,
            "error": str(e),
            "company_name": company_name,
            "client_id": client_id
        }
    finally:
        if 'client_mgr' in locals():
            await client_mgr.close()
