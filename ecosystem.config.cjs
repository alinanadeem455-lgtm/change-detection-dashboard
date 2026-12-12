module.exports = {
  apps: [
    {
      name: "change-detection-dashboard",
      script: "bash",
      args: "-c \"source .venv/bin/activate && streamlit run app/main.py --server.port 3000 --server.address 0.0.0.0 --server.headless true\"",
      interpreter: "none",
      cwd: "/home/user/webapp/change-detection-dashboard",
      env: {
        PYTHONUNBUFFERED: "1",
      },
      watch: false,
      instances: 1,
      exec_mode: "fork",
    },
  ],
};
