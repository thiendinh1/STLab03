"""Unit test cho PHẦN A (REQ-01 đến REQ-05): các hàm thuần của EduParking."""
from datetime import datetime, timedelta
import pytest

from parking_app import is_valid_plate, occupancy_rate, parked_hours, parking_fee

BASE_TIME = datetime(2026, 3, 1, 8, 0, 0)


class TestReq01Plate:
    """REQ-01: Biển số đúng dạng NNL-NNNNN (2 số, 1 chữ hoa, gạch nối, 5 số)."""

    def test_positive_standard_plate_is_valid(self):
        # Arrange
        plate = "59A-12345"
        # Act
        result = is_valid_plate(plate)
        # Assert
        assert result is True

    @pytest.mark.parametrize("plate", [
        "",
        "59a-12345",   # chữ thường
        "59A-1234",    # thiếu 1 số cuối
        "59A-123456",  # dư 1 số cuối
        "5A-12345",    # thiếu 1 số đầu
        "59AB-12345",  # dư 1 chữ cái
        "59A12345",    # thiếu dấu gạch nối
        "591-12345",   # vị trí chữ là số
    ])
    def test_negative_wrong_format_plate_is_invalid(self, plate):
        assert not is_valid_plate(plate)

    @pytest.mark.parametrize("plate", ["00A-00000", "99Z-99999"])
    def test_edge_min_and_max_plate_are_valid(self, plate):
        assert is_valid_plate(plate)


class TestReq02ParkedHours:
    """REQ-02: Làm tròn LÊN theo giờ, tối thiểu 1 giờ; đúng 60 phút tính 1 giờ; giờ ra < giờ vào báo INVALID_TIME."""

    @pytest.mark.parametrize("minutes, expected", [
        (90, 2),
        (150, 3),
    ])
    def test_positive_minutes_rounded_up_to_hours(self, minutes, expected):
        # Arrange
        time_in = BASE_TIME
        time_out = BASE_TIME + timedelta(minutes=minutes)
        # Act
        hours = parked_hours(time_in, time_out)
        # Assert
        assert hours == expected

    def test_negative_time_out_before_time_in_raises(self):
        time_in = BASE_TIME
        time_out = BASE_TIME - timedelta(minutes=1)
        with pytest.raises(ValueError, match="INVALID_TIME"):
            parked_hours(time_in, time_out)

    @pytest.mark.parametrize("minutes, expected", [
        (0, 1),     # ra ngay lập tức -> tối thiểu 1 giờ
        (1, 1),     # 1 phút -> làm tròn lên 1 giờ
        (59, 1),    # 59 phút -> 1 giờ
        (60, 1),    # đúng 60 phút -> 1 giờ (biên quan trọng)
        (61, 2),    # 61 phút -> làm tròn lên 2 giờ
        (120, 2),   # đúng 120 phút -> 2 giờ
    ])
    def test_edge_minute_boundaries(self, minutes, expected):
        time_out = BASE_TIME + timedelta(minutes=minutes)
        assert parked_hours(BASE_TIME, time_out) == expected


class TestReq03MotorbikeFee:
    """REQ-03: MOTORBIKE 5.000đ cho 4 giờ đầu, thêm 2.000đ/giờ, tối đa 30.000đ; số giờ < 1 báo INVALID_HOURS."""

    @pytest.mark.parametrize("hours, expected", [
        (2, 5_000),
        (10, 17_000),   # 5.000 + (10 - 4) * 2.000 = 17.000
    ])
    def test_positive_motorbike_fee_in_each_tier(self, hours, expected):
        # Arrange & Act
        fee = parking_fee("MOTORBIKE", hours)
        # Assert
        assert fee == expected

    @pytest.mark.parametrize("hours", [0, -1])
    def test_negative_invalid_hours_raises(self, hours):
        with pytest.raises(ValueError, match="INVALID_HOURS"):
            parking_fee("MOTORBIKE", hours)

    @pytest.mark.parametrize("hours, expected", [
        (1, 5_000),     # biên dưới hợp lệ
        (4, 5_000),     # mép cuối gói 4 giờ đầu
        (5, 7_000),     # giờ thêm đầu tiên: 5.000 + 2.000
        (16, 29_000),   # ngay dưới mức trần: 5.000 + 12 * 2.000 = 29.000
        (17, 30_000),   # chạm mức trần: 31.000 -> 30.000
        (18, 30_000),   # vượt mức trần vẫn giữ 30.000
    ])
    def test_edge_motorbike_tier_and_cap_boundaries(self, hours, expected):
        assert parking_fee("MOTORBIKE", hours) == expected


class TestReq04CarFeeAndVehicle:
    """REQ-04: CAR 20.000đ cho 2 giờ đầu, thêm 10.000đ/giờ, tối đa 200.000đ; loại xe khác báo INVALID_VEHICLE."""

    @pytest.mark.parametrize("hours, expected", [
        (1, 20_000),
        (5, 50_000),    # 20.000 + (5 - 2) * 10.000 = 50.000
    ])
    def test_positive_car_fee_in_each_tier(self, hours, expected):
        assert parking_fee("CAR", hours) == expected

    @pytest.mark.parametrize("vehicle", ["TRUCK", "BICYCLE", "car", ""])
    def test_negative_unknown_vehicle_raises(self, vehicle):
        with pytest.raises(ValueError, match="INVALID_VEHICLE"):
            parking_fee(vehicle, 2)

    @pytest.mark.parametrize("hours, expected", [
        (2, 20_000),    # mép cuối gói 2 giờ đầu
        (3, 30_000),    # giờ thêm đầu tiên: 20.000 + 10.000
        (19, 190_000),  # ngay dưới mức trần: 20.000 + 17 * 10.000 = 190.000
        (20, 200_000),  # chạm đúng mức trần: 20.000 + 18 * 10.000 = 200.000
        (21, 200_000),  # vượt mức trần vẫn giữ 200.000
    ])
    def test_edge_car_tier_and_cap_boundaries(self, hours, expected):
        assert parking_fee("CAR", hours) == expected


class TestReq05OccupancyRate:
    """REQ-05: Tỉ lệ lấp đầy = số xe / sức chứa * 100; sức chứa <= 0 báo INVALID_CAPACITY."""

    def test_positive_fraction_uses_approx(self):
        # Arrange
        occupied, capacity = 1, 3
        # Act
        rate = occupancy_rate(occupied, capacity)
        # Assert
        assert rate == pytest.approx(33.3333, abs=1e-4)

    def test_positive_half_full_is_50_percent(self):
        assert occupancy_rate(5, 10) == 50.0

    @pytest.mark.parametrize("capacity", [0, -5])
    def test_negative_non_positive_capacity_raises(self, capacity):
        with pytest.raises(ValueError, match="INVALID_CAPACITY"):
            occupancy_rate(1, capacity)

    @pytest.mark.parametrize("occupied, capacity, expected", [
        (0, 10, 0.0),       # bãi trống hoàn toàn
        (10, 10, 100.0),    # bãi đầy 100%
    ])
    def test_edge_empty_and_full_lot(self, occupied, capacity, expected):
        assert occupancy_rate(occupied, capacity) == expected
