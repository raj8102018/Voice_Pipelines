-- Setup pgvector for Gemini Embeddings (auto-detected dimensions)
-- Run this in your Supabase SQL Editor
-- Note: The system will automatically detect the actual embedding dimensions

-- Step 1: Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Step 2: Add embedding column to client_knowledge_base table
-- Using 3072 dimensions based on current Gemini model
ALTER TABLE client_knowledge_base 
ADD COLUMN IF NOT EXISTS embedding vector(3072);

-- Step 3: Create vector index for fast similarity search
-- This index will dramatically speed up vector similarity searches
CREATE INDEX IF NOT EXISTS idx_client_knowledge_embedding 
ON client_knowledge_base 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Step 4: Create a similarity search function for RAG
-- This function finds the most similar knowledge entries
CREATE OR REPLACE FUNCTION match_knowledge_entries(
    query_embedding vector(3072),
    client_id_param uuid,
    match_threshold float DEFAULT 0.7,
    match_count int DEFAULT 5
)
RETURNS TABLE (
    id uuid,
    title text,
    content text,
    content_type text,
    tags text[],
    priority int,
    similarity float
)
LANGUAGE sql STABLE
AS $$
    SELECT
        ckb.id,
        ckb.title,
        ckb.content,
        ckb.content_type,
        ckb.tags,
        ckb.priority,
        1 - (ckb.embedding <=> query_embedding) as similarity
    FROM client_knowledge_base ckb
    WHERE 
        ckb.client_id = client_id_param
        AND ckb.embedding IS NOT NULL
        AND 1 - (ckb.embedding <=> query_embedding) > match_threshold
    ORDER BY ckb.embedding <=> query_embedding
    LIMIT match_count;
$$;

-- Step 5: Create a function to get knowledge summary (Tier 1)
CREATE OR REPLACE FUNCTION get_knowledge_summary(
    client_id_param uuid
)
RETURNS TABLE (
    id uuid,
    title text,
    content text,
    similarity float
)
LANGUAGE sql STABLE
AS $$
    SELECT
        ckb.id,
        ckb.title,
        ckb.content,
        1.0 as similarity  -- Tier 1 summary always has highest priority
    FROM client_knowledge_base ckb
    WHERE 
        ckb.client_id = client_id_param
        AND ckb.content_type = 'quick_summary'
        AND ckb.embedding IS NOT NULL
    ORDER BY ckb.priority ASC
    LIMIT 1;
$$;

-- Step 6: Create a function to update embeddings for existing entries
-- This will be useful when you want to add embeddings to existing knowledge
CREATE OR REPLACE FUNCTION update_knowledge_embedding(
    entry_id uuid,
    new_embedding vector(3072)
)
RETURNS void
LANGUAGE sql
AS $$
    UPDATE client_knowledge_base 
    SET embedding = new_embedding
    WHERE id = entry_id;
$$;

-- Step 7: Create a function to get embedding statistics
CREATE OR REPLACE FUNCTION get_embedding_stats(
    client_id_param uuid
)
RETURNS TABLE (
    total_entries int,
    entries_with_embeddings int,
    entries_without_embeddings int
)
LANGUAGE sql STABLE
AS $$
    SELECT
        COUNT(*) as total_entries,
        COUNT(embedding) as entries_with_embeddings,
        COUNT(*) - COUNT(embedding) as entries_without_embeddings
    FROM client_knowledge_base
    WHERE client_id = client_id_param;
$$;

-- Step 8: Create a function to clean up orphaned embeddings
-- This removes embeddings for deleted knowledge entries
CREATE OR REPLACE FUNCTION cleanup_orphaned_embeddings()
RETURNS int
LANGUAGE sql
AS $$
    DELETE FROM client_knowledge_base 
    WHERE embedding IS NOT NULL 
    AND id NOT IN (
        SELECT id FROM client_knowledge_base 
        WHERE embedding IS NOT NULL
    );
    
    GET DIAGNOSTICS result = ROW_COUNT;
    RETURN result;
$$;

-- Verification queries (run these to check setup):

-- Check if pgvector is enabled
SELECT * FROM pg_extension WHERE extname = 'vector';

-- Check table structure
SELECT column_name, data_type, is_nullable 
FROM information_schema.columns 
WHERE table_name = 'client_knowledge_base' 
AND column_name = 'embedding';

-- Check if index was created
SELECT indexname, indexdef 
FROM pg_indexes 
WHERE tablename = 'client_knowledge_base' 
AND indexname LIKE '%embedding%';

-- Check if functions were created
SELECT routine_name, routine_type 
FROM information_schema.routines 
WHERE routine_schema = 'public' 
AND routine_name LIKE '%knowledge%';

-- Test the similarity search function (will return empty if no embeddings yet)
SELECT * FROM match_knowledge_entries(
    '[0.1, 0.2, 0.3, ...]'::vector(3072),  -- Replace with actual embedding
    '00000000-0000-0000-0000-000000000000'::uuid,  -- Replace with actual client_id
    0.5,
    3
);
