"""
Setup Script for AI Trading Agent

Run this to verify your installation and setup.
"""

import sys
import subprocess
from pathlib import Path


def check_python_version():
    """Check Python version."""
    print("Checking Python version...")
    version = sys.version_info
    
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} - OK")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} - Need 3.8+")
        return False


def check_dependencies():
    """Check if key dependencies are installed."""
    print("\nChecking key dependencies...")
    
    required = [
        'pandas',
        'numpy',
        'yfinance',
        'loguru',
        'pyyaml',
        'scikit-learn'
    ]
    
    missing = []
    
    for package in required:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - Not installed")
            missing.append(package)
    
    return len(missing) == 0, missing


def check_directories():
    """Check if required directories exist."""
    print("\nChecking directory structure...")
    
    base_dir = Path(__file__).parent
    
    required_dirs = [
        'src/market_data',
        'src/features',
        'src/strategy',
        'src/risk',
        'src/execution',
        'src/monitoring',
        'src/backtest',
        'src/utils',
        'data/raw',
        'data/processed',
        'data/models',
        'logs',
        'examples'
    ]
    
    all_exist = True
    
    for dir_path in required_dirs:
        full_path = base_dir / dir_path
        if full_path.exists():
            print(f"✅ {dir_path}")
        else:
            print(f"❌ {dir_path} - Missing")
            all_exist = False
    
    return all_exist


def check_config():
    """Check if config file exists."""
    print("\nChecking configuration...")
    
    config_path = Path(__file__).parent / 'config.yaml'
    
    if config_path.exists():
        print("✅ config.yaml exists")
        return True
    else:
        print("❌ config.yaml not found")
        return False


def create_env_file():
    """Create .env file from example if it doesn't exist."""
    print("\nChecking environment file...")
    
    env_path = Path(__file__).parent / '.env'
    env_example_path = Path(__file__).parent / '.env.example'
    
    if env_path.exists():
        print("✅ .env file exists")
        return True
    
    if env_example_path.exists():
        # Copy example to .env
        with open(env_example_path, 'r') as f:
            content = f.read()
        
        with open(env_path, 'w') as f:
            f.write(content)
        
        print("✅ Created .env from .env.example")
        print("⚠️  Remember to add your API keys if needed!")
        return True
    
    print("❌ .env.example not found")
    return False


def main():
    """Run all setup checks."""
    
    print("="*60)
    print("AI TRADING AGENT - SETUP CHECK")
    print("="*60)
    
    checks = []
    
    # Python version
    checks.append(("Python Version", check_python_version()))
    
    # Dependencies
    deps_ok, missing = check_dependencies()
    checks.append(("Dependencies", deps_ok))
    
    # Directories
    checks.append(("Directory Structure", check_directories()))
    
    # Config
    checks.append(("Configuration", check_config()))
    
    # Environment
    checks.append(("Environment File", create_env_file()))
    
    # Summary
    print("\n" + "="*60)
    print("SETUP SUMMARY")
    print("="*60)
    
    all_passed = True
    for name, passed in checks:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{name:.<40} {status}")
        if not passed:
            all_passed = False
    
    print("="*60)
    
    if all_passed:
        print("\n🎉 All checks passed! You're ready to trade!")
        print("\nNext steps:")
        print("1. Read QUICKSTART.md")
        print("2. Configure config.yaml")
        print("3. Run: python main.py")
    else:
        print("\n⚠️  Some checks failed. Please fix the issues above.")
        
        if not deps_ok:
            print("\nTo install missing dependencies:")
            print("  pip install -r requirements.txt")
            print("\nOr install individually:")
            for package in missing:
                print(f"  pip install {package}")
    
    print()


if __name__ == "__main__":
    main()

