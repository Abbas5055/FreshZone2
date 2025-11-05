#!/usr/bin/env python3
"""
FreshZone Integration Test Script
Tests the basic setup and connectivity of the FreshZone platform
"""

import os
import sys
import requests
import json
import time
from pathlib import Path

def test_api_health():
    """Test if the API is running and healthy"""
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✅ API Health Check: PASSED")
            return True
        else:
            print(f"❌ API Health Check: FAILED - Status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ API Health Check: FAILED - {e}")
        return False

def test_api_docs():
    """Test if API documentation is accessible"""
    try:
        response = requests.get("http://localhost:8000/docs", timeout=5)
        if response.status_code == 200:
            print("✅ API Documentation: ACCESSIBLE")
            return True
        else:
            print(f"❌ API Documentation: FAILED - Status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ API Documentation: FAILED - {e}")
        return False

def test_api_endpoints():
    """Test basic API endpoints"""
    endpoints = [
        ("/", "Root endpoint"),
        ("/api", "API info endpoint"),
        ("/api/categories", "Categories endpoint"),
        ("/api/products/featured", "Featured products endpoint")
    ]

    success_count = 0
    for endpoint, description in endpoints:
        try:
            response = requests.get(f"http://localhost:8000{endpoint}", timeout=5)
            if response.status_code in [200, 401]:  # 401 is expected for protected endpoints
                print(f"✅ {description}: ACCESSIBLE")
                success_count += 1
            else:
                print(f"❌ {description}: FAILED - Status {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"❌ {description}: FAILED - {e}")

    return success_count == len(endpoints)

def test_docker_containers():
    """Test if Docker containers are running"""
    import subprocess

    try:
        # Check if Docker containers are running
        result = subprocess.run(
            ["docker-compose", "-f", "docker-compose.dev.yml", "ps"],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            # Check for running containers
            lines = result.stdout.split('\n')
            running_count = 0
            for line in lines:
                if 'Up' in line and ('freshzone' in line.lower() or 'postgres' in line.lower() or 'redis' in line.lower()):
                    running_count += 1

            if running_count >= 3:  # At least postgres, redis, and backend
                print(f"✅ Docker Containers: RUNNING ({running_count} services)")
                return True
            else:
                print(f"❌ Docker Containers: INSUFFICIENT ({running_count} services)")
                return False
        else:
            print("❌ Docker Containers: FAILED - Could not check status")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        print(f"❌ Docker Containers: FAILED - {e}")
        return False

def test_database_connectivity():
    """Test database connectivity through API"""
    try:
        response = requests.get("http://localhost:8000/api/categories", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                print(f"✅ Database Connectivity: WORKING ({len(data)} categories found)")
                return True
            else:
                print("⚠️ Database Connectivity: LIMITED - No categories found")
                return True  # Still considered working, just no data
        else:
            print(f"❌ Database Connectivity: FAILED - Status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Database Connectivity: FAILED - {e}")
        return False

def test_flutter_structure():
    """Test if Flutter project structure exists"""
    required_files = [
        "mobile/pubspec.yaml",
        "mobile/lib/main.dart",
        "mobile/lib/features/auth/auth_provider.dart",
        "mobile/lib/features/shared/services/api_service.dart"
    ]

    success_count = 0
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ Flutter File: EXISTS - {file_path}")
            success_count += 1
        else:
            print(f"❌ Flutter File: MISSING - {file_path}")

    return success_count == len(required_files)

def test_environment_files():
    """Test if environment configuration files exist"""
    env_files = [
        ".env.development",
        ".env.production",
        "docker-compose.dev.yml",
        "docker-compose.prod.yml"
    ]

    success_count = 0
    for env_file in env_files:
        if Path(env_file).exists():
            print(f"✅ Config File: EXISTS - {env_file}")
            success_count += 1
        else:
            print(f"❌ Config File: MISSING - {env_file}")

    return success_count == len(env_files)

def main():
    """Run all integration tests"""
    print("🧪 FreshZone Integration Test Suite")
    print("=" * 50)

    tests = [
        ("Docker Containers", test_docker_containers),
        ("API Health", test_api_health),
        ("API Documentation", test_api_docs),
        ("API Endpoints", test_api_endpoints),
        ("Database Connectivity", test_database_connectivity),
        ("Flutter Structure", test_flutter_structure),
        ("Environment Files", test_environment_files)
    ]

    passed_tests = 0
    total_tests = len(tests)

    for test_name, test_func in tests:
        print(f"\n🔍 Testing {test_name}...")
        try:
            if test_func():
                passed_tests += 1
        except Exception as e:
            print(f"❌ {test_name}: ERROR - {e}")

    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed_tests}/{total_tests} tests passed")

    if passed_tests == total_tests:
        print("🎉 All tests passed! FreshZone is ready to use.")
        print("\n📱 Next Steps:")
        print("1. Start Flutter development: cd mobile && flutter run")
        print("2. View API docs: http://localhost:8000/docs")
        print("3. Access monitoring: http://localhost:3001 (Grafana)")
        return 0
    else:
        print("⚠️ Some tests failed. Check the output above for details.")
        print("\n🔧 Troubleshooting:")
        print("1. Start services: docker-compose -f docker-compose.dev.yml up -d")
        print("2. Check logs: docker-compose -f docker-compose.dev.yml logs -f")
        print("3. Ensure all files are properly created")
        return 1

if __name__ == "__main__":
    sys.exit(main())