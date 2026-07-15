# LẤY DANH SÁCH SINH VIÊN CỦA MỘT KHÓA HỌC

## Giới thiệu

Bài tập này yêu cầu xây dựng một API bằng FastAPI và SQLAlchemy để lấy danh sách sinh viên đã đăng ký một khóa học cụ thể. API này cần tuân thủ các quy tắc nghiệp vụ về trạng thái đăng ký, trạng thái sinh viên, và phải xử lý các trường hợp khóa học không tồn tại hoặc không có sinh viên.

## Chức năng

API chính được triển khai là:

*   **GET `/courses/{course_id}/students`**: Lấy danh sách sinh viên của một khóa học. Trả về thông tin khóa học (ID, tên), tổng số sinh viên, và danh sách chi tiết các sinh viên (ID, họ tên, email). Danh sách sinh viên được lọc theo trạng thái (STUDYING, COMPLETED cho đăng ký; ACTIVE cho sinh viên) và được sắp xếp theo tên sinh viên tăng dần.

## PHẦN 1: PHÂN TÍCH VÀ ĐỀ XUẤT ĐA GIẢI PHÁP

### 6.1. Phân tích đầu vào và đầu ra

*   **Dữ liệu nào phải được kiểm tra đầu tiên?**
    *   `course_id` từ URL path. Cần kiểm tra sự tồn tại của `Course` với `course_id` này trước tiên. Nếu khóa học không tồn tại, API phải trả về lỗi 404.

*   **Điều kiện nào dùng để lọc `Enrollment`?**
    *   `Enrollment.status` phải là `STUDYING` hoặc `COMPLETED`. Các đăng ký có trạng thái `CANCELLED` sẽ bị loại bỏ.

*   **Điều kiện nào dùng để lọc `Student`?**
    *   `Student.status` phải là `ACTIVE`. Các sinh viên có trạng thái `INACTIVE` sẽ bị loại bỏ khỏi danh sách cuối cùng.

*   **Làm thế nào để loại bỏ sinh viên trùng?**
    *   Sử dụng mệnh đề `DISTINCT` trên `Student.id` trong truy vấn SQL/ORM để đảm bảo mỗi sinh viên chỉ xuất hiện một lần trong kết quả, ngay cả khi họ có nhiều đăng ký hợp lệ cho cùng một khóa học (mặc dù trường hợp này ít xảy ra nếu mỗi sinh viên chỉ có một đăng ký cho một khóa học duy nhất). Hơn nữa, việc lọc và `join` sau đó lấy `Student` objects sẽ tự nhiên cho ra các đối tượng sinh viên riêng biệt.

*   **Trường hợp nào trả về danh sách rỗng?**
    *   Khóa học tồn tại, nhưng không có `Enrollment` nào thỏa mãn điều kiện (`status` là `STUDYING` hoặc `COMPLETED`).
    *   Khóa học tồn tại và có `Enrollment` thỏa mãn điều kiện, nhưng tất cả `Student` liên quan đến các `Enrollment` đó đều có `status` là `INACTIVE`.
    *   **Lưu ý quan trọng:** Không trả về 404 chỉ vì danh sách sinh viên rỗng. Trả về cấu trúc JSON với `total_students: 0` và `students: []`.

### 6.2. Đề xuất tối thiểu hai giải pháp

**Giải pháp 1: Truy vấn `Enrollment` rồi dùng vòng lặp (hoặc truy vấn `IN`)**

1.  **Bước 1:** Truy vấn bảng `Course` để kiểm tra sự tồn tại của `course_id`. Nếu không tồn tại, trả về 404. Lấy `course_name`.
2.  **Bước 2:** Truy vấn bảng `Enrollment` để lấy tất cả `enrollment` có `course_id` tương ứng và `status IN ('STUDYING', 'COMPLETED')`. Lấy ra danh sách các `student_id` duy nhất từ kết quả này.
3.  **Bước 3:** Sử dụng danh sách `student_id` ở trên để truy vấn bảng `Student`. Lọc `Student` với `id IN (danh_sach_student_id)` và `status = 'ACTIVE'`. Đảm bảo các `Student` này là duy nhất và sắp xếp theo `full_name`.
4.  **Bước 4:** Xây dựng đối tượng phản hồi từ `course_id`, `course_name` và danh sách `Student` đã lọc.

**Giải pháp 2: Sử dụng `JOIN` giữa `Student` và `Enrollment`**

1.  **Bước 1:** Truy vấn bảng `Course` để kiểm tra sự tồn tại của `course_id`. Nếu không tồn tại, trả về 404. Lấy `course_name`.
2.  **Bước 2:** Thực hiện một truy vấn `JOIN` giữa bảng `Student` và bảng `Enrollment` trên điều kiện `Student.id = Enrollment.student_id`.
3.  **Bước 3:** Áp dụng các điều kiện lọc trực tiếp trong truy vấn JOIN:
    *   `Enrollment.course_id = {course_id}`
    *   `Enrollment.status IN ('STUDYING', 'COMPLETED')`
    *   `Student.status = 'ACTIVE'`
4.  **Bước 4:** Sử dụng `DISTINCT` trên `Student.id` để đảm bảo mỗi sinh viên chỉ xuất hiện một lần và sắp xếp kết quả theo `Student.full_name`.
5.  **Bước 5:** Xây dựng đối tượng phản hồi từ `course_id`, `course_name` và danh sách `Student` đã lọc.

## PHẦN 2: SO SÁNH VÀ LỰA CHỌN

### 6.3. Lập bảng so sánh

| Tiêu chí          | Giải pháp dùng vòng lặp (hoặc IN) | Giải pháp dùng JOIN                                 |
| :---------------- | :------------------------------- | :-------------------------------------------------- |
| **Độ dễ hiểu**    | Dễ hiểu từng bước logic tuần tự.  | Yêu cầu hiểu biết về SQL JOIN và cách ORM ánh xạ.   |
| **Số câu truy vấn**| 3 câu truy vấn (Course, Enrollment, Student) | 2 câu truy vấn (Course, JOIN Student & Enrollment) |
| **Tốc độ (dữ liệu nhỏ)**| Tốt. Overhead của nhiều roundtrip không đáng kể. | Rất tốt. Thường nhanh hơn một chút.                 |
| **Tốc độ (dữ liệu lớn)**| Có nguy cơ chậm do nhiều roundtrip hoặc `IN` clause với danh sách ID quá lớn. Có thể gây N+1 query nếu không cẩn thận. | Rất tốt. Tận dụng tối đa khả năng xử lý của CSDL.  |
| **Bộ nhớ sử dụng**| Có thể cần lưu trữ tạm thời danh sách ID sinh viên trong bộ nhớ ứng dụng. | Hầu hết xử lý trên CSDL, ít tốn bộ nhớ ứng dụng cho dữ liệu trung gian. |
| **Khả năng bảo trì**| Dài dòng hơn, khó theo dõi khi có nhiều điều kiện lọc phức tạp. | Gọn gàng hơn trong code ORM, dễ thêm/sửa điều kiện lọc. |
| **Khả năng mở rộng**| Khó mở rộng nếu cần thêm các điều kiện lọc hoặc liên kết với nhiều bảng khác. | Rất tốt, dễ dàng thêm các JOIN và điều kiện `WHERE` khác. |

**Phân tích bổ sung:**

*   **Giải pháp nào dễ hiểu hơn với người mới?** Giải pháp dùng vòng lặp/truy vấn IN có thể dễ hiểu hơn với người mới bắt đầu vì nó mô phỏng cách tư duy từng bước. Tuy nhiên, khi sử dụng ORM, giải pháp JOIN cũng có thể được viết một cách trực quan.
*   **Giải pháp nào tạo nhiều câu truy vấn hơn?** Giải pháp dùng vòng lặp/truy vấn IN tạo nhiều câu truy vấn hơn (thường là 3).
*   **Khi có 1.000 sinh viên, giải pháp nào phù hợp hơn?** Giải pháp dùng JOIN phù hợp hơn. Với 1.000 sinh viên, việc truyền danh sách ID vào mệnh đề `IN` có thể vẫn hiệu quả, nhưng khi số lượng lớn hơn nữa, JOIN sẽ vượt trội về hiệu suất và tránh được các vấn đề về giới hạn kích thước câu truy vấn.
*   **Giải pháp nào dễ thêm điều kiện lọc?** Giải pháp dùng JOIN dễ thêm điều kiện lọc hơn vì tất cả logic lọc nằm trong một truy vấn duy nhất.
*   **Giải pháp nào có nguy cơ gây chậm API?** Giải pháp dùng vòng lặp có nguy cơ gây chậm API cao hơn do số lượng roundtrip đến CSDL lớn hơn và khả năng gặp vấn đề N+1 query nếu không được tối ưu đúng cách.

### 6.4. Lựa chọn giải pháp

*   **Giải pháp được chọn:** Giải pháp 2: **Sử dụng `JOIN` giữa `Student` và `Enrollment`**.

*   **Lý do lựa chọn:**
    *   **Hiệu suất:** Với dữ liệu lớn, JOIN thường có hiệu suất vượt trội do tận dụng tối đa khả năng tối ưu truy vấn của hệ quản trị cơ sở dữ liệu. Nó giảm thiểu số lượng roundtrip tới database so với việc thực hiện nhiều truy vấn riêng biệt.
    *   **Tính toàn vẹn của logic:** Tất cả các điều kiện lọc (trạng thái khóa học, trạng thái đăng ký, trạng thái sinh viên) và điều kiện join được đặt trong một truy vấn duy nhất, giúp đảm bảo tính nhất quán và dễ quản lý.
    *   **Code gọn gàng:** Khi sử dụng ORM như SQLAlchemy, việc thực hiện JOIN và áp dụng các điều kiện lọc thường dẫn đến code ngắn gọn, dễ đọc và dễ bảo trì hơn.
    *   **Khả năng mở rộng:** Dễ dàng thêm các điều kiện lọc hoặc join với các bảng khác trong tương lai nếu yêu cầu nghiệp vụ thay đổi mà không cần tái cấu trúc đáng kể.

*   **Bối cảnh mà giải pháp còn lại (dùng vòng lặp/truy vấn IN) phù hợp:**
    *   Khi dữ liệu cực kỳ nhỏ, sự khác biệt về hiệu suất giữa hai giải pháp là không đáng kể, và giải pháp dùng vòng lặp có thể dễ hiểu hơn cho người mới bắt đầu. 
    *   Khi cần xử lý logic phức tạp trên dữ liệu trung gian mà không thể biểu diễn trực tiếp bằng một truy vấn SQL JOIN duy nhất, hoặc khi các bảng không có quan hệ trực tiếp nhưng cần kết nối logic qua code ứng dụng.

*   **Sự đánh đổi khi lựa chọn giải pháp JOIN:**
    *   **Yêu cầu kiến thức:** Cần có hiểu biết tốt về cách hoạt động của JOIN trong SQL và cách ORM ánh xạ chúng. Điều này có thể là một rào cản nhỏ cho những người mới bắt đầu với cơ sở dữ liệu quan hệ hoặc ORM.
    *   **Truy vấn phức tạp hơn:** Mặc dù code ORM có thể gọn gàng, truy vấn SQL được tạo ra có thể phức tạp hơn một chút so với các truy vấn độc lập đơn giản. Tuy nhiên, đây là một đánh đổi xứng đáng cho hiệu suất và tính nhất quán.

## PHẦN 3: THIẾT KẾ VÀ TRIỂN KHAI

### 6.5. Thiết kế các bước thực hiện (Lưu đồ/Tuần tự)

1.  **Start**
2.  **Input:** Nhận `course_id` từ URL path của yêu cầu GET.
3.  **Database Session:** Mở một phiên làm việc cơ sở dữ liệu (DB Session).
4.  **Kiểm tra Khóa học:**
    *   Truy vấn bảng `Course` để tìm khóa học với `id = course_id`.
    *   **IF** khóa học không tồn tại:
        *   Trả về lỗi `HTTP 404 NOT FOUND` với thông báo 