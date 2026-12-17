#!/usr/bin/env python3
"""
provision_aws_demo.py
Crea RDS PostgreSQL 16, corre migraciones y siembra datos de demo.

Uso:
    python scripts/provision_aws_demo.py --region us-east-1
    python scripts/provision_aws_demo.py --seed-only
    python scripts/provision_aws_demo.py --destroy
    python scripts/provision_aws_demo.py --reset

Prerequisitos:
    pip install boto3
    aws configure
"""
from __future__ import annotations
import argparse, os, re, subprocess, sys, time
from pathlib import Path

try:
    import boto3
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "boto3", "--quiet"])
    import boto3

REPO_ROOT   = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"

DEFAULTS = dict(
    db_instance_id="credito-hipotecario-demo",
    db_name="credito_hipotecario",
    db_user="demo_admin",
    db_password="DemoPass2024!",
    instance_class="db.t3.micro",
    engine_version="16.3",
    region="us-east-1",
    port=5432,
)

def _load_env(f):
    out = {}
    if Path(f).exists():
        for line in Path(f).read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                out[k.strip()] = v.strip()
    return out

def _update_env(f, updates):
    content = Path(f).read_text() if Path(f).exists() else ""
    for k, v in updates.items():
        pat = rf"^{re.escape(k)}\s*=.*$"
        rep = f"{k}={v}"
        if re.search(pat, content, re.MULTILINE):
            content = re.sub(pat, rep, content, flags=re.MULTILINE)
        else:
            content += f"\n{k}={v}"
    Path(f).write_text(content)
    print(f"   OK .env actualizado")

def _run(cmd, cwd=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env or os.environ.copy())
    if r.returncode != 0:
        print(f"ERROR: {' '.join(cmd)}", file=sys.stderr)
        sys.exit(r.returncode)

def _wait(client, iid, target="available", timeout=720, poll=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        resp = client.describe_db_instances(DBInstanceIdentifier=iid)
        inst = resp["DBInstances"][0]
        st = inst["DBInstanceStatus"]
        print(f"   RDS: {st:<25}", end="\r", flush=True)
        if st == target:
            print(f"\n   RDS {target}")
            return inst
        time.sleep(poll)
    sys.exit(f"RDS timeout: {target}")

def get_or_create(args):
    rds = boto3.client("rds", region_name=args.region)
    try:
        resp = rds.describe_db_instances(DBInstanceIdentifier=args.db_instance_id)
        inst = resp["DBInstances"][0]
        if inst["DBInstanceStatus"] != "available":
            inst = _wait(rds, args.db_instance_id)
        ep = inst["Endpoint"]["Address"]
        print(f"   Instancia existente: {ep}")
        return ep
    except rds.exceptions.DBInstanceNotFoundFault:
        pass
    print(f"   Creando db.t3.micro PG16 en {args.region} (~5-10 min)…")
    rds.create_db_instance(
        DBInstanceIdentifier=args.db_instance_id,
        DBName=args.db_name,
        MasterUsername=args.db_user,
        MasterUserPassword=args.db_password,
        DBInstanceClass=args.instance_class,
        Engine="postgres",
        EngineVersion=args.engine_version,
        AllocatedStorage=20,
        StorageType="gp2",
        PubliclyAccessible=True,
        Port=args.port,
        BackupRetentionPeriod=0,
        DeletionProtection=False,
        Tags=[{"Key": "Project", "Value": "credito-hipotecario-demo"}],
    )
    inst = _wait(rds, args.db_instance_id)
    return inst["Endpoint"]["Address"]

def open_sg(args):
    try:
        import urllib.request
        my_ip = urllib.request.urlopen("https://api.ipify.org", timeout=5).read().decode()
        cidr = f"{my_ip}/32"
        print(f"   Tu IP: {my_ip}")
    except Exception:
        cidr = "0.0.0.0/0"
        print("   IP no detectada, usando 0.0.0.0/0 (solo demo)")
    rds = boto3.client("rds", region_name=args.region)
    ec2 = boto3.client("ec2", region_name=args.region)
    resp = rds.describe_db_instances(DBInstanceIdentifier=args.db_instance_id)
    for sg in resp["DBInstances"][0].get("VpcSecurityGroups", []):
        sg_id = sg["VpcSecurityGroupId"]
        try:
            ec2.authorize_security_group_ingress(
                GroupId=sg_id,
                IpPermissions=[{"IpProtocol": "tcp", "FromPort": args.port,
                                 "ToPort": args.port,
                                 "IpRanges": [{"CidrIp": cidr}]}],
            )
            print(f"   OK SG {sg_id} abierto en {args.port}/tcp")
        except Exception as e:
            print(f"   {'ya existia' if 'Duplicate' in str(e) else str(e)}")

def migrate(db_url):
    env = {**os.environ, "DATABASE_URL": db_url}
    print("   Ejecutando alembic upgrade head…")
    _run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND_DIR, env=env)
    print("   OK migraciones")

def seed(db_url, reset):
    env = {**os.environ, "DATABASE_URL": db_url, "SEED_DATABASE_URL": db_url}
    cmd = [sys.executable, "-m", "app.seed"] + (["--reset"] if reset else [])
    _run(cmd, cwd=BACKEND_DIR, env=env)

def destroy(args):
    rds = boto3.client("rds", region_name=args.region)
    try:
        rds.delete_db_instance(
            DBInstanceIdentifier=args.db_instance_id,
            SkipFinalSnapshot=True, DeleteAutomatedBackups=True,
        )
        print(f"   OK instancia {args.db_instance_id} eliminandose (~5 min)")
    except rds.exceptions.DBInstanceNotFoundFault:
        print("   Instancia no encontrada")

def main():
    p = argparse.ArgumentParser(description="AWS RDS provisioner — Credito Hipotecario Demo")
    p.add_argument("--region",         default=DEFAULTS["region"])
    p.add_argument("--db-instance-id", default=DEFAULTS["db_instance_id"])
    p.add_argument("--db-name",        default=DEFAULTS["db_name"])
    p.add_argument("--db-user",        default=DEFAULTS["db_user"])
    p.add_argument("--db-password",    default=DEFAULTS["db_password"])
    p.add_argument("--instance-class", default=DEFAULTS["instance_class"])
    p.add_argument("--engine-version", default=DEFAULTS["engine_version"])
    p.add_argument("--port",           default=DEFAULTS["port"], type=int)
    p.add_argument("--env-file",       default=str(REPO_ROOT / ".env"))
    p.add_argument("--seed-only", action="store_true")
    p.add_argument("--reset",     action="store_true")
    p.add_argument("--destroy",   action="store_true")
    args = p.parse_args()

    print("\nCredito Hipotecario — AWS RDS Demo")
    print("=" * 40)

    if args.destroy:
        print("\nEliminando…"); destroy(args); return

    if args.seed_only:
        print("\nSolo seed")
        url = _load_env(args.env_file).get("DATABASE_URL", "")
        if not url: sys.exit("ERROR: DATABASE_URL no en .env")
        seed(url, args.reset); return

    print("\n[1] RDS")
    ep = get_or_create(args)
    print("\n[2] Security Group")
    open_sg(args)
    url = f"postgresql+psycopg://{args.db_user}:{args.db_password}@{ep}:{args.port}/{args.db_name}"
    print("\n[3] .env")
    _update_env(args.env_file, {"DATABASE_URL": url})
    print("\n[4] Migraciones")
    migrate(url)
    print("\n[5] Seed")
    seed(url, args.reset)

    print("\n" + "=" * 40)
    print("LISTO en AWS RDS")
    print(f"  Host: {ep}")
    print(f"  DB:   {args.db_name}")
    print(f"  URL:  {url}")
    print("\nCredenciales:")
    print("  admin@creditohipotecario.cl / Admin1234!")
    print("  analista@creditohipotecario.cl / Analista1234!")
    print(f"\nLimpiar: python scripts/provision_aws_demo.py --destroy")

if __name__ == "__main__":
    main()
