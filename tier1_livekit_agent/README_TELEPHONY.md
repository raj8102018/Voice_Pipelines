# Tier 1 Telephony Integration with LiveKit SIP

This directory contains the complete telephony integration for Tier 1 using **LiveKit SIP** with **Twilio** as the SIP trunking provider.

## 🎯 Overview

Instead of using WebSocket gateways, we're using **LiveKit's native SIP support** which provides:

- ✅ **Direct SIP Integration**: No gateway service needed
- ✅ **Better Performance**: Native SIP protocol handling
- ✅ **Production Ready**: Recommended approach for telephony
- ✅ **Full Feature Support**: DTMF, call transfers, HD voice, etc.

## 📁 File Structure

```
tier1_livekit_agent/
├── sip_config/                    # SIP configuration files
│   ├── outbound_trunk.json        # Outbound trunk configuration (uses your existing Twilio setup)
│   └── setup_complete.json        # Generated after setup
├── setup_sip.py                   # SIP setup script
├── test_sip_integration.py        # SIP integration tests
├── make_call.py                   # Updated for SIP integration
├── call_agent.py                  # Agent logic (unchanged)
├── outbound-trunk.json            # Your existing Twilio configuration
└── README_TELEPHONY.md           # This file
```

## 🚀 Quick Start

### 1. Prerequisites

- LiveKit Cloud project
- Twilio account with Elastic SIP Trunking
- Phone number purchased from Twilio
- Environment variables configured

### 2. Setup Environment Variables

Add these to your `.env` file:

```bash
# LiveKit Configuration
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_api_key
LIVEKIT_API_SECRET=your_api_secret

# Twilio Configuration
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+1234567890
TWILIO_TRUNK_DOMAIN=your-trunk-domain.pstn.twilio.com

# OpenAI Configuration
OPENAI_API_KEY=your_openai_key
```

### 3. Twilio Configuration

Your Twilio configuration is already set up in `outbound-trunk.json`:

- **Trunk Domain**: `pravidhiai-voice.pstn.twilio.com`
- **Phone Number**: `+12565403513`
- **Authentication**: Username/password configured

### 4. Run SIP Setup

```bash
cd tier1_livekit_agent
python setup_sip.py
```

This creates:
- LiveKit outbound trunk (using your existing Twilio configuration)

### 5. Test Integration

```bash
# Test SIP configuration
python test_sip_integration.py

# Test outbound calls
python make_call.py

# Test with specific lead
python make_call.py <lead_id>
```

## 🔧 Configuration Details

### SIP Trunks

**Outbound Trunk**: Makes outgoing calls through Twilio
- Authentication: Username/password
- Transport: TLS for security
- Features: Media encryption, destination country routing
- Configuration: Uses existing `outbound-trunk.json` file

## 📞 Call Flow

### Outbound Calls

1. **Script calls** `make_call.py`
2. **Lead fetched** from database
3. **Room created** with lead metadata
4. **Agent dispatched** to room
5. **SIP participant** created to dial lead
6. **Call connected** when lead answers

## 🧪 Testing

### Test Scripts

- `test_sip_integration.py`: Comprehensive SIP testing
- `test_real_lead_integration.py`: Database integration testing
- `test_make_call_database.py`: Call orchestration testing

### Manual Testing

1. **Outbound Test**: Run `python make_call.py`
2. **Database Test**: Verify lead status updates
3. **Agent Test**: Check conversation logging

## 🔍 Troubleshooting

### Common Issues

1. **403 Forbidden**: Check credentials and SIP URI
2. **404 Not Found**: Verify trunk IDs and phone numbers
3. **Call doesn't connect**: Check Twilio trunk configuration
4. **Agent doesn't answer**: Verify agent name and room creation

### Debug Steps

1. Run `python test_sip_integration.py`
2. Check Twilio logs in console
3. Check LiveKit logs in dashboard
4. Verify all configuration files

### Logs to Check

- Twilio Console: Call logs and errors
- LiveKit Dashboard: Room and participant logs
- Application logs: Agent and database operations

## 🔒 Security

### Best Practices

- Use environment variables for credentials
- Enable TLS for all SIP connections
- Use strong authentication passwords
- Monitor usage and costs
- Consider IP restrictions for production

### Production Considerations

- Use dedicated Twilio accounts
- Implement proper error handling
- Set up monitoring and alerting
- Regular security audits
- Backup configurations

## 📈 Scaling

### Horizontal Scaling

- Multiple phone numbers
- Multiple SIP trunks
- Load balancing across regions
- Agent pool scaling

### Performance Optimization

- Krisp noise cancellation
- HD voice support
- Optimized audio codecs
- Connection pooling

## 🔄 Integration Points

### Database Integration

- Lead management
- Call records
- Conversation logging
- Status updates

### Agent Integration

- Lead context passing
- Function tools
- Conversation memory
- Call completion

### External Systems

- CRM integration
- Analytics platforms
- Monitoring systems
- Billing systems

## 📚 Documentation

- [LiveKit SIP Documentation](https://docs.livekit.io/sip.md)
- [Twilio SIP Trunking](https://www.twilio.com/docs/sip-trunking)
- [LiveKit Agents](https://docs.livekit.io/agents/)
- [LiveKit Cloud](https://cloud.livekit.io/)

## 🆘 Support

### Getting Help

1. Check troubleshooting section
2. Review test output
3. Check documentation links
4. Verify configuration files

### Common Solutions

- **Setup issues**: Run `setup_sip.py` again
- **Connection issues**: Check environment variables
- **Call issues**: Verify Twilio configuration
- **Agent issues**: Check agent name and dispatch rule

## 🎉 Success Indicators

When everything is working correctly:

- ✅ `test_sip_integration.py` passes all tests
- ✅ Inbound calls connect to agent
- ✅ Outbound calls reach leads
- ✅ Database updates correctly
- ✅ Conversation logging works
- ✅ Call completion functions properly

## 🚀 Next Steps

After telephony integration is complete:

1. **Deploy to Production**: Use proper credentials and security
2. **Monitor Performance**: Set up logging and monitoring
3. **Scale Up**: Add more phone numbers and trunks
4. **Optimize**: Fine-tune audio quality and performance
5. **Integrate**: Connect with external systems
