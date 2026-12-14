import pytest


@pytest.fixture
def doctor_token(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "doctor@hospital.com", "password": "doctorpassword"},
    )
    return res.json()["access_token"]


@pytest.fixture
def patient_token(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "patient@hospital.com", "password": "patientpassword"},
    )
    return res.json()["access_token"]


@pytest.fixture
def admin_token(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "admin@example.com", "password": "adminpassword"},
    )
    return res.json()["access_token"]


def test_doctor_can_access_doctor_dashboard(client, doctor_token):
    # AC: Role-Based Authentication: Doctor accesses doctor portal
    res = client.get(
        "/api/v1/doctor/dashboard",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["role"] == "doctor"
    assert "active_appointments_count" in data


def test_doctor_can_list_patients(client, doctor_token):
    # AC: Role-Based Authentication: Doctor retrieves patient records
    res = client.get(
        "/api/v1/doctor/patients",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert res.status_code == 200
    patients = res.json()
    assert isinstance(patients, list)
    assert len(patients) >= 1
    assert all(p["role"] == "patient" for p in patients)


def test_patient_cannot_access_doctor_dashboard(client, patient_token):
    # AC: Role-Based Authentication: Patient trying to access doctor dashboard gets 403
    res = client.get(
        "/api/v1/doctor/dashboard",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert res.status_code == 403
    assert "forbidden" in res.json()["detail"].lower()


def test_patient_can_access_patient_dashboard(client, patient_token):
    # AC: Role-Based Authentication: Patient accesses patient dashboard
    res = client.get(
        "/api/v1/patient/dashboard",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["role"] == "patient"
    assert "upcoming_appointments" in data


def test_doctor_cannot_access_patient_dashboard(client, doctor_token):
    # AC: Role-Based Authentication: Doctor trying to access patient dashboard gets 403
    res = client.get(
        "/api/v1/patient/dashboard",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert res.status_code == 403


def test_admin_can_access_both_portals(client, admin_token):
    # AC: Role-Based Authentication: Admin has access across dashboards
    res_doc = client.get(
        "/api/v1/doctor/dashboard",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_doc.status_code == 200

    res_pat = client.get(
        "/api/v1/patient/dashboard",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_pat.status_code == 200
