# 🚀 Multi-Tenant Migration Guide

## 📋 **Overview**

This guide will walk you through migrating your single-tenant voice agent platform to a multi-tenant architecture. The migration involves creating new database tables, adding client context to existing data, and setting up the infrastructure for serving multiple clients.

## ⚠️ **Important Notes**

- **Backup First**: Always backup your database before running migrations
- **Test Environment**: Test the migration on a copy of your production data first
- **Downtime**: Plan for minimal downtime during the migration

## 🔧 **Step 1: Prepare Your Environment**

1. **Ensure you have access to your Supabase project**
   - Go to [Supabase Dashboard](https://supabase.com/dashboard)
   - Select your voice agent project
   - Navigate to the SQL Editor

2. **Verify your current database structure**
   - Check that all existing tables are working correctly
   - Ensure your voice agent is functioning properly

## 📊 **Step 2: Run the SQL Migration**

1. **Open the SQL Editor in Supabase**
   - Go to: `https://supabase.com/dashboard/project/[YOUR_PROJECT]/sql/new`
   - Replace `[YOUR_PROJECT]` with your actual project ID

2. **Copy and paste the migration script**
   - Open the file: `multi_tenant_migration.sql`
   - Copy the entire contents
   - Paste into the Supabase SQL editor

3. **Execute the migration**
   - Click "Run" to execute the script
   - Monitor for any errors
   - The script will create all necessary tables and columns

## 🔍 **Step 3: Verify the Migration**

1. **Check table creation**
   - Run the verification queries at the end of the migration script
   - Ensure all tables were created successfully
   - Verify that `client_id` columns were added to existing tables

2. **Verify default client**
   - Check that a default client was created
   - Note the default client ID for future reference

## 🧪 **Step 4: Test the Migration**

1. **Run the migration verification script**
   ```bash
   cd tier1_livekit_agent/scripts
   python migrate_to_multi_tenant_supabase.py
   ```

2. **Verify database connectivity**
   - Ensure all new tables are accessible
   - Check that existing data is properly linked to the default client

## 🎯 **Step 5: Create Your First Real Client**

1. **Create a new client record**
   ```python
   # Example client creation
   client_data = {
       'name': 'Your Company Name',
       'company_name': 'Your Company Inc.',
       'domain': 'yourcompany.com',
       'custom_prompt': 'You are a professional sales representative for Your Company Inc. Your mission is to schedule product demonstrations and qualify leads for our enterprise software solutions.',
       'status': 'active',
       'subscription_plan': 'professional'
   }
   
   client = await client_manager.create_client(client_data)
   ```

2. **Assign existing data to the new client**
   - Update leads, calls, and sessions to use the new client ID
   - Ensure data isolation between clients

## 🔧 **Step 6: Update Your Application Code**

1. **Modify your agent initialization**
   - Pass `client_id` when creating agents
   - Use client-specific prompts and configurations

2. **Update database operations**
   - Ensure all queries filter by `client_id`
   - Implement proper client isolation

## 📈 **Step 7: Test Multi-Tenancy**

1. **Create test data for multiple clients**
   - Add sample leads and calls for different clients
   - Verify data separation

2. **Test client-specific features**
   - Verify that agents use client-specific prompts
   - Test knowledge base isolation
   - Ensure metrics are client-specific

## 🚨 **Troubleshooting**

### **Common Issues**

1. **Vector extension not available**
   ```sql
   -- Enable the vector extension if not available
   CREATE EXTENSION IF NOT EXISTS vector;
   ```

2. **Permission errors**
   - Ensure your Supabase user has the necessary permissions
   - Check RLS (Row Level Security) policies

3. **Data migration failures**
   - Check for foreign key constraints
   - Verify that referenced tables exist

### **Rollback Plan**

If you need to rollback the migration:

1. **Drop new tables**
   ```sql
   DROP TABLE IF EXISTS client_metrics;
   DROP TABLE IF EXISTS audit_logs;
   DROP TABLE IF EXISTS client_configurations;
   DROP TABLE IF EXISTS tool_calls;
   DROP TABLE IF EXISTS client_knowledge_base;
   DROP TABLE IF EXISTS clients;
   ```

2. **Remove added columns**
   ```sql
   ALTER TABLE agents DROP COLUMN IF EXISTS client_id;
   ALTER TABLE agents DROP COLUMN IF EXISTS is_global;
   ALTER TABLE leads DROP COLUMN IF EXISTS client_id;
   ALTER TABLE calls DROP COLUMN IF EXISTS client_id;
   ALTER TABLE sessions DROP COLUMN IF EXISTS client_id;
   ALTER TABLE conversation_messages DROP COLUMN IF EXISTS client_id;
   ```

## 🎉 **Migration Complete!**

After completing these steps, your platform will support:

- ✅ **Multiple clients** with isolated data
- ✅ **Client-specific agent personas** and prompts
- ✅ **Vector-based knowledge bases** for RAG
- ✅ **Tool usage tracking** for observability
- ✅ **Performance metrics** per client
- ✅ **Audit logging** for compliance

## 🔮 **Next Steps**

1. **Create additional clients** as needed
2. **Implement client onboarding** workflows
3. **Add client management** dashboard
4. **Set up billing** and usage tracking
5. **Implement advanced features** like client-specific integrations

## 📞 **Need Help?**

If you encounter issues during migration:

1. Check the migration logs for specific error messages
2. Verify your Supabase project configuration
3. Ensure all dependencies are properly installed
4. Test with a small subset of data first

---

**Good luck with your migration! 🚀**


