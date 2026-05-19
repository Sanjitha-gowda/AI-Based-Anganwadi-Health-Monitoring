<script>
  async function login() {
    const role = document.getElementById("role").value;
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value.trim();

    if (!email || !password) {
      alert("❌ Enter Email & Password");
      return;
    }

    try {
      const res = await fetch("http://127.0.0.1:5000/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password })
      });

      const data = await res.json();
      console.log("Response:", data);

      if (data.success && data.token) {
        localStorage.setItem("token", data.token);
        localStorage.setItem("role", data.role || role);

        alert("✅ Login successful!");

        if (data.role === "worker") {
          window.location.href = "anganwadi-dashboard.html";
        } else {
          window.location.href = "parent-dashboard.html";
        }

      } else {
        alert("❌ " + (data.message || "Invalid credentials"));
      }

    } catch (err) {
      console.log(err);
      alert("❌ Cannot connect to backend. Make sure the backend server is running on http://127.0.0.1:5000");
    }
  }
</script>
