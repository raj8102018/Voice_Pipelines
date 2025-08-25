-- Multi-Tenant Voice Agent Platform Migration Script (Corrected for Actual Schema)
-- Run this in your Supabase SQL editor: https://supabase.com/dashboard/project/[YOUR_PROJECT]/sql/new
-- 
-- This script will:
-- 1. Enable the vector extension (required for embeddings)
-- 2. Create new multi-tenant tables
-- 3. Add client_id columns to existing tables
-- 4. Add enhanced columns for better conversation storage
-- 5. Create performance indexes
--
-- WARNING: This modifies your database schema. Run on a backup first!
-- NOTE: This script is corrected to match your actual database schema

-- =============================================================================
-- 0. ENABLE VECTOR EXTENSION (REQUIRED FOR EMBEDDINGS)
-- =============================================================================

-- Enable the pgvector extension for vector operations
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify the extension is enabled
SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';

-- =============================================================================
-- 1. CREATE NEW MULTI-TENANT TABLES
-- =============================================================================

-- Clients table - Core multi-tenancy foundation
CREATE TABLE IF NOT EXISTS public.clients (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    name text NOT NULL,
    company_name text NOT NULL,
    domain text UNIQUE,
    status text DEFAULT 'active' CHECK (status = ANY (ARRAY['active', 'inactive', 'suspended'])),
    custom_prompt text NOT NULL,
    agent_voice_id text,
    agent_language text DEFAULT 'en',
    business_hours jsonb DEFAULT '{}',
    call_rules jsonb DEFAULT '{}',
    contact_email text,
    contact_phone text,
    billing_address jsonb DEFAULT '{}',
    subscription_plan text DEFAULT 'basic',
    monthly_call_limit integer DEFAULT 1000,
    concurrent_calls_limit integer DEFAULT 10,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now(),
    trial_ends_at timestamp with time zone,
    CONSTRAINT clients_pkey PRIMARY KEY (id)
);

-- Client knowledge base for RAG support
CREATE TABLE IF NOT EXISTS public.client_knowledge_base (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    client_id uuid NOT NULL REFERENCES public.clients(id),
    title text NOT NULL,
    content text NOT NULL,
    content_type text DEFAULT 'faq' CHECK (content_type = ANY (ARRAY['faq', 'product', 'policy', 'procedure', 'script'])),
    embedding vector(1536), -- This will work after enabling the vector extension
    tags text[] DEFAULT '{}',
    priority integer DEFAULT 1,
    is_active boolean DEFAULT true,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now(),
    CONSTRAINT client_knowledge_base_pkey PRIMARY KEY (id)
);

-- Tool usage tracking for observability
CREATE TABLE IF NOT EXISTS public.tool_calls (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    client_id uuid NOT NULL REFERENCES public.clients(id),
    call_id uuid REFERENCES public.calls(id),
    session_id uuid REFERENCES public.sessions(id),
    tool_name text NOT NULL,
    tool_arguments jsonb NOT NULL,
    tool_result jsonb,
    tool_error text,
    message_id uuid REFERENCES public.conversation_messages(id),
    conversation_context text,
    execution_time_ms integer,
    success boolean DEFAULT true,
    created_at timestamp with time zone DEFAULT now(),
    CONSTRAINT tool_calls_pkey PRIMARY KEY (id)
);

-- Client-specific configurations and feature flags
CREATE TABLE IF NOT EXISTS public.client_configurations (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    client_id uuid NOT NULL REFERENCES public.clients(id),
    feature_flags jsonb DEFAULT '{}',
    crm_integration jsonb DEFAULT '{}',
    calendar_integration jsonb DEFAULT '{}',
    payment_integration jsonb DEFAULT '{}',
    custom_fields jsonb DEFAULT '{}',
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now(),
    CONSTRAINT client_configurations_pkey PRIMARY KEY (id),
    CONSTRAINT client_configurations_client_id_unique UNIQUE (client_id)
);

-- Audit logging for compliance
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    client_id uuid NOT NULL REFERENCES public.clients(id),
    action text NOT NULL,
    entity_type text NOT NULL,
    entity_id uuid,
    old_values jsonb,
    new_values jsonb,
    user_id uuid,
    user_email text,
    ip_address inet,
    created_at timestamp with time zone DEFAULT now(),
    CONSTRAINT audit_logs_pkey PRIMARY KEY (id)
);

-- Client performance metrics
CREATE TABLE IF NOT EXISTS public.client_metrics (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    client_id uuid NOT NULL REFERENCES public.clients(id),
    total_calls integer DEFAULT 0,
    successful_calls integer DEFAULT 0,
    failed_calls integer DEFAULT 0,
    average_call_duration numeric,
    average_response_time numeric,
    conversation_success_rate numeric,
    leads_generated integer DEFAULT 0,
    appointments_scheduled integer DEFAULT 0,
    conversions integer DEFAULT 0,
    metric_date date NOT NULL,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now(),
    CONSTRAINT client_metrics_pkey PRIMARY KEY (id),
    CONSTRAINT client_metrics_client_date_unique UNIQUE (client_id, metric_date)
);

-- =============================================================================
-- 2. ADD CLIENT_ID COLUMNS TO EXISTING TABLES
-- =============================================================================

-- Link agents to clients
ALTER TABLE public.agents ADD COLUMN IF NOT EXISTS client_id uuid REFERENCES public.clients(id);
ALTER TABLE public.agents ADD COLUMN IF NOT EXISTS is_global boolean DEFAULT false;

-- Link leads to clients
ALTER TABLE public.leads ADD COLUMN IF NOT EXISTS client_id uuid REFERENCES public.clients(id);

-- Link calls to clients
ALTER TABLE public.calls ADD COLUMN IF NOT EXISTS client_id uuid REFERENCES public.clients(id);

-- Link sessions to clients
ALTER TABLE public.sessions ADD COLUMN IF NOT EXISTS client_id uuid REFERENCES public.clients(id);

-- Link conversation messages to clients
ALTER TABLE public.conversation_messages ADD COLUMN IF NOT EXISTS client_id uuid REFERENCES public.clients(id);

-- =============================================================================
-- 3. ADD ENHANCED COLUMNS TO CALLS TABLE
-- =============================================================================

-- Full conversation transcript
ALTER TABLE public.calls ADD COLUMN IF NOT EXISTS full_transcript text;

-- AI-generated conversation summary
ALTER TABLE public.calls ADD COLUMN IF NOT EXISTS conversation_summary text;

-- Sentiment analysis score
ALTER TABLE public.calls ADD COLUMN IF NOT EXISTS sentiment_score numeric;

-- Detected conversation intent
ALTER TABLE public.calls ADD COLUMN IF NOT EXISTS intent_detected text;

-- =============================================================================
-- 4. ADD VECTOR EMBEDDING COLUMN TO CONVERSATION MESSAGES
-- =============================================================================

-- Vector embeddings for semantic search and memory
ALTER TABLE public.conversation_messages ADD COLUMN IF NOT EXISTS embedding vector(1536);

-- =============================================================================
-- 5. CREATE PERFORMANCE INDEXES
-- =============================================================================

-- Indexes on client_id columns for fast filtering
CREATE INDEX IF NOT EXISTS idx_leads_client_id ON public.leads(client_id);
CREATE INDEX IF NOT EXISTS idx_calls_client_id ON public.calls(client_id);
CREATE INDEX IF NOT EXISTS idx_sessions_client_id ON public.sessions(client_id);
CREATE INDEX IF NOT EXISTS idx_conversation_messages_client_id ON public.conversation_messages(client_id);
CREATE INDEX IF NOT EXISTS idx_client_knowledge_base_client_id ON public.client_knowledge_base(client_id);
CREATE INDEX IF NOT EXISTS idx_tool_calls_client_id ON public.tool_calls(client_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_client_id ON public.audit_logs(client_id);
CREATE INDEX IF NOT EXISTS idx_client_metrics_client_id ON public.client_metrics(client_id);

-- Vector similarity indexes for semantic search (only if vector extension is working)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') THEN
        -- Create vector indexes
        EXECUTE 'CREATE INDEX IF NOT EXISTS idx_client_knowledge_base_embedding ON public.client_knowledge_base USING ivfflat (embedding vector_cosine_ops)';
        EXECUTE 'CREATE INDEX IF NOT EXISTS idx_conversation_messages_embedding ON public.conversation_messages USING ivfflat (embedding vector_cosine_ops)';
        RAISE NOTICE 'Vector indexes created successfully';
    ELSE
        RAISE NOTICE 'Vector extension not available - skipping vector indexes';
    END IF;
END $$;

-- =============================================================================
-- 6. INSERT DEFAULT CLIENT
-- =============================================================================

-- Create a default client for existing data
INSERT INTO public.clients (
    name, 
    company_name, 
    domain, 
    custom_prompt,
    status,
    subscription_plan
) VALUES (
    'Default Client',
    'Default Company',
    'default.local',
    'You are a professional voice assistant for outbound sales calls. Your interface is voice. You will be polite, professional, and engaging. Allow the user to end the conversation naturally.',
    'active',
    'basic'
) ON CONFLICT (domain) DO NOTHING;

-- =============================================================================
-- 7. MIGRATE EXISTING DATA TO DEFAULT CLIENT
-- =============================================================================

-- Get the default client ID
DO $$
DECLARE
    default_client_id uuid;
BEGIN
    SELECT id INTO default_client_id FROM public.clients WHERE domain = 'default.local';
    
    IF default_client_id IS NOT NULL THEN
        -- Update existing data to use the default client
        UPDATE public.agents SET client_id = default_client_id, is_global = false WHERE client_id IS NULL;
        UPDATE public.leads SET client_id = default_client_id WHERE client_id IS NULL;
        UPDATE public.calls SET client_id = default_client_id WHERE client_id IS NULL;
        UPDATE public.sessions SET client_id = default_client_id WHERE client_id IS NULL;
        UPDATE public.conversation_messages SET client_id = default_client_id WHERE client_id IS NULL;
        
        RAISE NOTICE 'Migrated existing data to default client: %', default_client_id;
    ELSE
        RAISE NOTICE 'Default client not found, skipping data migration';
    END IF;
END $$;

-- =============================================================================
-- 8. VERIFICATION QUERIES
-- =============================================================================

-- Check if vector extension is enabled
SELECT 
    CASE 
        WHEN extname = 'vector' THEN '✅ Vector extension enabled'
        ELSE '❌ Vector extension not available'
    END as vector_status
FROM pg_extension WHERE extname = 'vector';

-- Check if all tables were created
SELECT 
    expected_tables.table_name,
    CASE WHEN t.table_name IS NOT NULL THEN '✅ Created' ELSE '❌ Missing' END as status
FROM (
    VALUES 
        ('clients'),
        ('client_knowledge_base'),
        ('tool_calls'),
        ('client_configurations'),
        ('audit_logs'),
        ('client_metrics')
) AS expected_tables(table_name)
LEFT JOIN information_schema.tables t ON t.table_name = expected_tables.table_name AND t.table_schema = 'public';

-- Check if client_id columns were added
SELECT 
    expected_columns.column_name,
    expected_columns.table_name,
    CASE WHEN c.column_name IS NOT NULL THEN '✅ Added' ELSE '❌ Missing' END as status
FROM (
    VALUES 
        ('agents', 'client_id'),
        ('leads', 'client_id'),
        ('calls', 'client_id'),
        ('sessions', 'client_id'),
        ('conversation_messages', 'client_id')
) AS expected_columns(table_name, column_name)
LEFT JOIN information_schema.columns c ON c.table_name = expected_columns.table_name AND c.column_name = expected_columns.column_name AND c.table_schema = 'public';

-- Check default client
SELECT 
    id,
    name,
    company_name,
    domain,
    status
FROM public.clients 
WHERE domain = 'default.local';

-- =============================================================================
-- MIGRATION COMPLETE! 🎉
-- =============================================================================
--
-- Next steps:
-- 1. Run the migration script again to verify everything is working
-- 2. Create additional clients as needed
-- 3. Assign data to specific clients
-- 4. Test the multi-tenant functionality
--
-- Note: If vector extension is not available, you can still use the platform
-- without vector embeddings. The embedding columns will be created but won't
-- support vector operations until the extension is enabled.
