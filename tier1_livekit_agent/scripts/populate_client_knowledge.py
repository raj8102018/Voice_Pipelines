 #!/usr/bin/env python3
"""
Populate Client Knowledge Base with Context for RAG
This script helps populate the client_knowledge_base table with relevant information
for each client to enable intelligent, context-aware conversations.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Any

from shared.database import client_manager
from shared.models.client import ClientKnowledgeBase

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sample knowledge base entries for different client types
SAMPLE_KNOWLEDGE_BASE = {
    "pravidhi_ai": {
        # TIER 1: Quick Summary (loaded at session start)
        "quick_summary": {
            "title": "Client Quick Summary - Pravidhi AI",
            "content": """
            Pravidhi AI is an AI company selling voice AI agents for sales and support.
            Key products: Voice AI Platform, Conversational AI, AI Business Intelligence.
            Target: B2B companies wanting to automate customer interactions.
            Value prop: 40% engagement increase, 60% task reduction, 3-5x ROI in 6 months.
            """,
            "content_type": "quick_summary",
            "tags": ["summary", "overview", "quick"],
            "priority": 1
        },
        
        # TIER 2: Detailed Knowledge (accessed via RAG during calls)
        "company_info": {
            "title": "Company Overview - Pravidhi AI",
            "content": """
            Pravidhi AI is a leading artificial intelligence company specializing in:
            - Voice AI and conversational AI solutions
            - Natural language processing
            - Machine learning applications
            - AI-powered business automation
            
            Founded in 2025, we help businesses leverage AI to improve customer engagement,
            automate processes, and drive growth through intelligent automation.
            
            Our mission is to democratize AI technology and make it accessible to businesses
            of all sizes, enabling them to compete in the AI-first economy.
            """,
            "content_type": "company",
            "tags": ["company", "overview", "AI", "automation", "mission"],
            "priority": 2
        },
        "products": {
            "title": "Product Portfolio",
            "content": """
            Our flagship products include:
            
            1. Voice AI Agent Platform
               - Multi-tenant voice AI solution
               - Customizable agent personas
               - Integration with existing CRM systems
               - Real-time analytics and reporting
               - Multi-language support
               - Advanced conversation analytics
            
            2. Conversational AI Solutions
               - Customer support automation
               - Lead qualification and nurturing
               - Appointment scheduling
               - Multi-language support
               - Sentiment analysis
               - Intent detection
            
            3. AI Business Intelligence
               - Predictive analytics
               - Customer behavior analysis
               - Performance optimization
               - ROI tracking
               - Custom dashboards
               - Automated reporting
            """,
            "content_type": "product",
            "tags": ["products", "voice AI", "conversational AI", "analytics", "platform"],
            "priority": 3
        },
        "sales_scripts": {
            "title": "Sales Conversation Guidelines",
            "content": """
            When speaking with prospects about our AI solutions:
            
            Key Talking Points:
            - Emphasize ROI: "Our clients see 40% increase in customer engagement"
            - Highlight efficiency: "Reduce manual tasks by 60%"
            - Focus on growth: "Scale your business without scaling headcount"
            - Competitive advantage: "Stay ahead of competitors who are already using AI"
            
            Common Objections & Responses:
            - "It's too expensive" → "What's the cost of not automating? Most clients see ROI in 3-6 months"
            - "We don't need AI" → "Your competitors are already using it. Early adopters gain market advantage"
            - "It's too complex" → "We handle the complexity, you get the results. Implementation takes 2-4 weeks"
            - "We're too small" → "AI levels the playing field. Small companies can compete with enterprise solutions"
            
            Discovery Questions:
            - "What's your biggest customer service challenge?"
            - "How much time do your team members spend on repetitive tasks?"
            - "What would 24/7 customer support mean for your business?"
            - "How do you currently handle lead qualification?"
            
            Always ask discovery questions to understand their specific needs.
            """,
            "content_type": "script",
            "tags": ["sales", "script", "objections", "talking points", "discovery"],
            "priority": 4
        },
        "faqs": {
            "title": "Frequently Asked Questions",
            "content": """
            Q: How quickly can we implement your solution?
            A: Most clients are live within 2-4 weeks, depending on complexity. We provide a detailed implementation timeline during onboarding.
            
            Q: What kind of support do you provide?
            A: 24/7 technical support, dedicated account manager, comprehensive training, and ongoing optimization support.
            
            Q: Can we customize the AI agent's personality?
            A: Absolutely! We create custom personas that match your brand voice, values, and industry-specific requirements.
            
            Q: How do you ensure data security?
            A: Enterprise-grade security with SOC2 compliance, data encryption, GDPR support, and regular security audits.
            
            Q: What's the typical ROI for your clients?
            A: Our clients see 3-5x ROI within the first 6 months of implementation, with some achieving break-even in as little as 2 months.
            
            Q: Do you integrate with our existing systems?
            A: Yes! We integrate with all major CRM systems, helpdesk platforms, and can build custom integrations for your specific needs.
            
            Q: What happens if we're not satisfied?
            A: We offer a 30-day satisfaction guarantee. If you're not completely satisfied, we'll work to fix any issues or provide a full refund.
            """,
            "content_type": "faq",
            "tags": ["FAQ", "implementation", "support", "security", "ROI", "integration", "guarantee"],
            "priority": 5
        },
        "industry_knowledge": {
            "title": "Industry Insights & Trends",
            "content": """
            Current AI Industry Trends (2024-2025):
            
            1. Voice-First Interfaces
               - 60% of searches will be voice-based by 2025
               - Smart speakers and voice assistants are mainstream
               - Businesses need voice AI to stay competitive
               - Voice commerce is growing 30% annually
            
            2. Conversational AI Adoption
               - 80% of businesses plan to implement conversational AI
               - Customer expectations for instant, 24/7 support
               - AI agents handle 70% of routine customer interactions
               - 65% of customers prefer self-service over human agents
            
            3. ROI & Business Impact
               - AI automation saves businesses 30-40% on operational costs
               - Improved customer satisfaction scores by 25%
               - 24/7 availability increases customer engagement by 40%
               - AI-powered sales teams see 50% higher conversion rates
            
            4. Competitive Landscape
               - Early adopters gain significant market advantage
               - AI is becoming a requirement, not a luxury
               - Companies without AI risk falling behind
               - 75% of enterprise companies have AI initiatives
            
            5. Industry-Specific Applications
               - Healthcare: Patient scheduling and triage
               - Finance: Customer support and fraud detection
               - Retail: Personalized shopping assistance
               - Real Estate: Lead qualification and scheduling
            """,
            "content_type": "industry",
            "tags": ["trends", "industry", "AI adoption", "competitive advantage", "ROI", "applications"],
            "priority": 6
        }
    }
}

async def populate_client_knowledge():
    """Populate the knowledge base for clients."""
    try:
        # Initialize client manager
        client_mgr = client_manager.ClientManager()
        await client_mgr.initialize()
        
        logger.info("🚀 Starting knowledge base population...")
        
        # Get all active clients
        clients = await client_mgr.list_active_clients()
        logger.info(f"Found {len(clients)} active clients")
        
        for client in clients:
            logger.info(f"📚 Populating knowledge for client: {client.company_name}")
            
            # Check if this client has sample knowledge
            client_domain = client.domain.replace('.local', '').replace('.com', '')
            if client_domain in SAMPLE_KNOWLEDGE_BASE:
                knowledge_entries = SAMPLE_KNOWLEDGE_BASE[client_domain]
                
                for entry_type, entry_data in knowledge_entries.items():
                    try:
                        # Add knowledge entry
                        knowledge_entry = await client_mgr.add_knowledge_entry(
                            client_id=client.id,
                            knowledge_data=entry_data
                        )
                        logger.info(f"✅ Added {entry_type} for {client.company_name}")
                        
                    except Exception as e:
                        logger.error(f"❌ Failed to add {entry_type} for {client.company_name}: {e}")
            else:
                # Create basic knowledge entry for new clients
                basic_knowledge = {
                    "title": f"Welcome to {client.company_name}",
                    "content": f"""
                    Welcome to {client.company_name}! This is your AI agent's knowledge base.
                    
                    To get started, add information about:
                    - Your company and products
                    - Sales scripts and talking points
                    - Frequently asked questions
                    - Industry knowledge and trends
                    
                    The more context you provide, the better your AI agent will perform!
                    """,
                    "content_type": "welcome",
                    "tags": ["welcome", "getting started"],
                    "priority": 1
                }
                
                try:
                    await client_mgr.add_knowledge_entry(
                        client_id=client.id,
                        knowledge_data=basic_knowledge
                    )
                    logger.info(f"✅ Added welcome knowledge for {client.company_name}")
                except Exception as e:
                    logger.error(f"❌ Failed to add welcome knowledge for {client.company_name}: {e}")
        
        logger.info("🎉 Knowledge base population completed!")
        
    except Exception as e:
        logger.error(f"❌ Error populating knowledge base: {e}")
    finally:
        await client_mgr.close()

async def search_knowledge_example():
    """Example of how to search the knowledge base."""
    try:
        client_mgr = client_manager.ClientManager()
        await client_mgr.initialize()
        
        # Get first client for example
        clients = await client_mgr.list_active_clients()
        if clients:
            client = clients[0]
            logger.info(f"🔍 Searching knowledge base for: {client.company_name}")
            
            # Search for AI-related content
            results = await client_mgr.search_knowledge_base(
                client_id=client.id,
                query="AI automation benefits",
                limit=3
            )
            
            logger.info(f"Found {len(results)} relevant entries:")
            for result in results:
                logger.info(f"  - {result.title}: {result.content[:100]}...")
        
    except Exception as e:
        logger.error(f"❌ Error searching knowledge base: {e}")
    finally:
        await client_mgr.close()

if __name__ == "__main__":
    print("🧠 Client Knowledge Base Population Tool")
    print("=" * 50)
    
    # Run knowledge population
    asyncio.run(populate_client_knowledge())
    
    print("\n🔍 Testing knowledge search...")
    asyncio.run(search_knowledge_example())
    
    print("\n✅ Knowledge base setup completed!")
    print("\nNext steps:")
    print("1. Customize knowledge entries for your specific clients")
    print("2. Add industry-specific information")
    print("3. Update sales scripts and FAQs")
    print("4. Integrate with your agent for RAG-powered conversations")
