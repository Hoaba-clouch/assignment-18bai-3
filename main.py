from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import engine, get_db, Base
import models
import schemas

# Create database tables if they don't exist
Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.get("/courses/{course_id}/students", response_model=schemas.CourseStudentsResponse)
def get_course_students(course_id: int, db: Session = Depends(get_db)):
    # 1. Check if course exists
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    # 2. Query students using JOIN
    #    Filter by Enrollment status (STUDYING, COMPLETED)
    #    Filter by Student status (ACTIVE)
    #    Ensure unique students (DISTINCT)
    #    Order by student full_name
    students_query = db.query(models.Student)\
        .join(models.Enrollment, models.Student.id == models.Enrollment.student_id)\
        .filter(
            models.Enrollment.course_id == course_id,
            models.Enrollment.status.in_(['STUDYING', 'COMPLETED']),
            models.Student.status == 'ACTIVE'
        )\
        .distinct(models.Student.id)\
        .order_by(models.Student.full_name)

    # Execute the query and get results
    students = students_query.all()

    # 3. Prepare the response
    return schemas.CourseStudentsResponse(
        course_id=course.id,
        course_name=course.name,
        total_students=len(students),
        students=[
            schemas.StudentBase(id=s.id, full_name=s.full_name, email=s.email)
            for s in students
        ]
    )

# Optional: Endpoint for initial data seeding for testing purposes
# Run this once after starting the server to populate your database with sample data.
@app.post("/seed_data", status_code=status.HTTP_201_CREATED)
def seed_data(db: Session = Depends(get_db)):
    if db.query(models.Student).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Data already seeded. To re-seed, clear your database first.")

    student1 = models.Student(full_name="Nguyễn Văn An", email="an@gmail.com", status="ACTIVE")
    student2 = models.Student(full_name="Trần Minh Bình", email="binh@gmail.com", status="ACTIVE")
    student3 = models.Student(full_name="Lê Thị Cúc", email="cuc@gmail.com", status="INACTIVE") # Will be filtered (INACTIVE)
    student4 = models.Student(full_name="Đỗ Gia Lộc", email="loc@gmail.com", status="ACTIVE")
    student5 = models.Student(full_name="Phan Văn Đạt", email="dat@gmail.com", status="ACTIVE") # Will be filtered (CANCELLED enrollment)

    course1 = models.Course(name="FastAPI Basic", status="OPEN")      # ID 1 (Expected output example course)
    course2 = models.Course(name="Python Foundation", status="OPEN") # ID 2 (Expected output example course - no students)
    course3 = models.Course(name="Advanced SQL", status="CLOSED")    # ID 3 (Course with students)
    course4 = models.Course(name="No Students Course", status="OPEN") # ID 4 (Course will be empty, demonstrating zero students)

    db.add_all([student1, student2, student3, student4, student5, course1, course2, course3, course4])
    db.commit()

    db.refresh(student1)
    db.refresh(student2)
    db.refresh(student3)
    db.refresh(student4)
    db.refresh(student5)
    db.refresh(course1)
    db.refresh(course2)
    db.refresh(course3)
    db.refresh(course4)

    # Enrollments for Course 1 (FastAPI Basic) - Should yield Nguyễn Văn An, Trần Minh Bình
    enrollment1_1 = models.Enrollment(student_id=student1.id, course_id=course1.id, status="STUDYING")
    enrollment1_2 = models.Enrollment(student_id=student2.id, course_id=course1.id, status="COMPLETED")
    enrollment1_3 = models.Enrollment(student_id=student3.id, course_id=course1.id, status="STUDYING") # Student INACTIVE, so filtered
    enrollment1_4 = models.Enrollment(student_id=student5.id, course_id=course1.id, status="CANCELLED") # Enrollment CANCELLED, so filtered

    # Enrollments for Course 3 (Advanced SQL) - For example, Lộc is enrolled
    enrollment3_1 = models.Enrollment(student_id=student4.id, course_id=course3.id, status="STUDYING")

    # Course 2 (Python Foundation) and Course 4 (No Students Course) will have no valid enrollments
    # This matches the 