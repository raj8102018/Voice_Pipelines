-- Create agents table for the voice agent platform
-- Run this in your Supabase SQL editor

CREATE TABLE IF NOT EXISTS agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(50),
    role VARCHAR(50) NOT NULL DEFAULT 'BDA',
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    total_leads_assigned INTEGER DEFAULT 0,
    total_calls_made INTEGER DEFAULT 0,
    conversion_rate DECIMAL(5,2) DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_active TIMESTAMP WITH TIME ZONE,
    notes TEXT,
    skills TEXT[] DEFAULT '{}',
    territories TEXT[] DEFAULT '{}',
    custom_fields JSONB DEFAULT '{}'
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_agents_email ON agents(email);
CREATE INDEX IF NOT EXISTS idx_agents_status ON agents(status);
CREATE INDEX IF NOT EXISTS idx_agents_role ON agents(role);

-- Add RLS (Row Level Security) policies if needed
-- ALTER TABLE agents ENABLE ROW LEVEL SECURITY;

-- Create a function to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_agents_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to automatically update updated_at
CREATE TRIGGER update_agents_updated_at_trigger
    BEFORE UPDATE ON agents
    FOR EACH ROW
    EXECUTE FUNCTION update_agents_updated_at();

-- Insert sample agent data (optional)
-- INSERT INTO agents (name, email, role, status, notes, skills, territories) 
-- VALUES (
--     'raj',
--     'rajendraprasad@pravidhiai.com',
--     'BDA',
--     'active',
--     'Primary BDA for outbound calling',
--     ARRAY['outbound_calling', 'lead_qualification', 'appointment_setting'],
--     ARRAY['India', 'APAC']
-- );
