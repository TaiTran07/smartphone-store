from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, IntegerField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional


class RegisterForm(FlaskForm):
    full_name = StringField("Họ và tên", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=191)])
    phone = StringField("Số điện thoại", validators=[Optional(), Length(max=30)])
    password = PasswordField("Mật khẩu", validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField("Xác nhận mật khẩu", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Đăng ký")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Length(max=191)])
    password = PasswordField("Mật khẩu", validators=[DataRequired()])
    submit = SubmitField("Đăng nhập")


class ContactForm(FlaskForm):
    full_name = StringField("Họ và tên", validators=[DataRequired(), Length(max=120)])
    phone = StringField("Số điện thoại", validators=[DataRequired(), Length(max=30)])
    email = StringField("Email", validators=[Optional(), Email(), Length(max=191)])
    message = TextAreaField("Nội dung", validators=[DataRequired(), Length(min=10)])
    submit = SubmitField("Gửi yêu cầu")


class CheckoutForm(FlaskForm):
    customer_name = StringField("Họ và tên", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=191)])
    phone = StringField("Số điện thoại", validators=[DataRequired(), Length(max=30)])
    address = StringField("Địa chỉ nhận hàng", validators=[DataRequired(), Length(max=255)])
    payment_method = SelectField(
        "Hình thức thanh toán",
        choices=[
            ("cod", "Thanh toán khi nhận hàng"),
            ("bank", "Chuyển khoản ngân hàng"),
            ("momo", "MoMo Demo"),
            ("zalopay", "ZaloPay Demo"),
        ],
        validators=[DataRequired()],
        default="cod",
    )
    note = TextAreaField("Ghi chú", validators=[Optional()])
    submit = SubmitField("Đặt hàng")


class ProductReviewForm(FlaskForm):
    customer_name = StringField("Tên hiển thị", validators=[DataRequired(), Length(max=120)])
    rating = IntegerField("Số sao", validators=[DataRequired()])
    content = TextAreaField("Nội dung", validators=[DataRequired(), Length(min=10)])
    submit = SubmitField("Gửi đánh giá")
