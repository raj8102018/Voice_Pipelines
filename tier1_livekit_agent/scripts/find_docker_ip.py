#!/usr/bin/env python3
"""
Script to help find Docker IP addresses for LiveKit Egress local testing.
"""

import subprocess
import sys
import platform

def run_command(command):
    """Run a command and return the output."""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        return result.stdout.strip()
    except Exception as e:
        return f"Error: {e}"

def find_docker_ip():
    """Find the Docker IP address for the current system."""
    print("🔍 Finding Docker IP addresses for LiveKit Egress setup...")
    print("=" * 60)
    
    system = platform.system().lower()
    
    if system == "windows" or system == "darwin":  # Windows or Mac
        print("🖥️  Detected Windows/Mac system")
        print("🔍 Running: docker run -it --rm alpine nslookup host.docker.internal")
        
        # Run the Docker command to find the IP
        result = run_command("docker run --rm alpine nslookup host.docker.internal")
        
        if "Address:" in result:
            # Extract IP address from the output
            lines = result.split('\n')
            for line in lines:
                if "Address:" in line and not "Addresses:" in line:
                    ip = line.split("Address:")[1].strip()
                    if ip and ip != "127.0.0.1":
                        print(f"✅ Found Docker IP: {ip}")
                        return ip
        
        print("⚠️  Could not find Docker IP automatically")
        print("💡 Try running manually: docker run --rm alpine nslookup host.docker.internal")
        
    elif system == "linux":
        print("🐧 Detected Linux system")
        print("💡 For Linux, try these common Docker IPs:")
        print("   - 172.17.0.1 (most common)")
        print("   - 172.18.0.1")
        print("   - 172.19.0.1")
        print("   - host.docker.internal (if configured)")
        
        # Test common IPs
        common_ips = ["172.17.0.1", "172.18.0.1", "172.19.0.1"]
        for ip in common_ips:
            print(f"🔍 Testing {ip}...")
            # You could add ping tests here if needed
        
        return "172.17.0.1"  # Default suggestion
    
    else:
        print(f"❓ Unknown system: {system}")
        print("💡 Please manually find your Docker IP address")
    
    return None

def update_config_template(ip):
    """Update the config template with the found IP."""
    if not ip:
        return
    
    print("\n📝 Updating egress-config.yaml template...")
    
    config_content = f"""# LiveKit Egress Configuration for Local Testing
# This configuration is optimized for local testing without cloud storage

# Required fields - replace with your actual LiveKit server details
api_key: "your-livekit-server-api-key"
api_secret: "your-livekit-server-api-secret"
ws_url: "ws://{ip}:7880"  # Use your LiveKit server IP

# Redis configuration - must be the same Redis used by your LiveKit server
redis:
  address: "{ip}:6379"  # Use your Redis server IP

# Enable insecure connections for local testing
insecure: true

# Log level for debugging
log_level: "debug"

# Health check port
health_port: 8080

# Prometheus metrics port
prometheus_port: 9090

# Chrome sandboxing disabled for local testing
enable_chrome_sandbox: false

# No cloud storage configuration - files will be saved locally
# Local files will be saved to the mounted directory: /out/
"""
    
    try:
        with open("egress-config.yaml", "w") as f:
            f.write(config_content)
        print("✅ Updated egress-config.yaml with Docker IP")
        print(f"📍 LiveKit URL: ws://{ip}:7880")
        print(f"📍 Redis Address: {ip}:6379")
    except Exception as e:
        print(f"❌ Error updating config: {e}")

def main():
    """Main function."""
    print("🎙️ LiveKit Egress Docker IP Finder")
    print("=" * 40)
    
    # Check if Docker is running
    docker_check = run_command("docker ps")
    if "Error" in docker_check or "Cannot connect" in docker_check:
        print("❌ Docker is not running or not accessible")
        print("💡 Please start Docker and try again")
        return
    
    print("✅ Docker is running")
    
    # Find Docker IP
    ip = find_docker_ip()
    
    if ip:
        print(f"\n🎯 Recommended Docker IP: {ip}")
        update_config_template(ip)
        
        print("\n📋 Next Steps:")
        print("1. Update your LiveKit API key and secret in egress-config.yaml")
        print("2. Run: ./deploy_egress_docker.sh")
        print("3. Test with your voice agent")
    else:
        print("\n💡 Manual Setup Required:")
        print("1. Find your Docker IP manually")
        print("2. Update egress-config.yaml with the correct IP")
        print("3. Run: ./deploy_egress_docker.sh")

if __name__ == "__main__":
    main()
