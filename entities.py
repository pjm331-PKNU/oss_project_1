"""게임에 나오는 것들 — Background(배경), Player(플레이어), Bullet(총알), Enemy(적)."""
import os
import random

import pygame

from settings import (
    ASSET_DIR, WIDTH, HEIGHT,
    PLAYER_FRAME, BULLET_FRAME, ENEMY_FRAMES,
    BACKGROUND_IMAGE, CLOUDS_IMAGE, BACKGROUND_SCALE, BACKGROUND_SPEED, CLOUDS_SPEED,
    PLAYER_SPEED, BULLET_SPEED, ENEMY_SPEED_MIN, ENEMY_SPEED_MAX,
)

_image_cache = {}


def load_frame(name, frame=None, scale=1):
    """assets/ 의 그림 name 에서 frame=(x, y, 가로, 세로) 칸 하나를 잘라 scale로 키운다.

    frame 이 None 이면 그림 전체. 픽셀 그림이라 부드럽게 하지 않고 픽셀 그대로 키운다.
    같은 그림은 한 번만 만들어 두고 다시 쓴다. pygame.display.set_mode() 다음에 불러야 한다.
    """
    key = (name, frame, scale)
    if key not in _image_cache:
        image = pygame.image.load(os.path.join(ASSET_DIR, name)).convert_alpha()
        if frame is not None:
            image = image.subsurface(pygame.Rect(frame))
        w, h = image.get_size()
        _image_cache[key] = pygame.transform.scale(image, (w * scale, h * scale))
    return _image_cache[key]


class Background:
    """아래로 천천히 흐르는 사막 배경 + 조금 더 빨리 흐르는 구름."""

    def __init__(self):
        self.ground = load_frame(BACKGROUND_IMAGE, scale=BACKGROUND_SCALE)
        self.clouds = load_frame(CLOUDS_IMAGE, scale=BACKGROUND_SCALE)
        self.x = (WIDTH - self.ground.get_width()) // 2  # 가운데 맞춤
        self.ground_y = 0
        self.clouds_y = 0

    def update(self):
        self.ground_y = (self.ground_y + BACKGROUND_SPEED) % self.ground.get_height()
        self.clouds_y = (self.clouds_y + CLOUDS_SPEED) % (HEIGHT + self.clouds.get_height())

    def draw(self, screen):
        # 같은 그림을 위아래로 이어 붙여 끊김 없이 반복한다.
        screen.blit(self.ground, (self.x, self.ground_y))
        screen.blit(self.ground, (self.x, self.ground_y - self.ground.get_height()))
        screen.blit(self.clouds, (self.x, self.clouds_y - self.clouds.get_height()))



class Player(pygame.sprite.Sprite):
    """화면 아래쪽에서 좌우로 움직이는 플레이어 비행기."""

    def __init__(self):
        super().__init__()
        self.original_image = load_frame(*PLAYER_FRAME)
        self.image = self.original_image.copy()
        self.rect = self.image.get_rect(midbottom=(WIDTH // 2, HEIGHT - 10))

        # Invulnerability settings
        self.invulnerable_until = 0

    def update(self, keys):
        """매 프레임 한 번 불린다. keys 는 pygame.key.get_pressed() 의 결과."""

        if keys[pygame.K_LEFT]:
            self.rect.x -= PLAYER_SPEED

        if keys[pygame.K_RIGHT]:
            self.rect.x += PLAYER_SPEED

        # 플레이어 상하 이동 기능
        if keys[pygame.K_UP]:
            self.rect.y -= PLAYER_SPEED

        if keys[pygame.K_DOWN]:
            self.rect.y += PLAYER_SPEED

        self.rect.left = max(0, self.rect.left)
        self.rect.right = min(WIDTH, self.rect.right)

        self.rect.top = max(0, self.rect.top)
        self.rect.bottom = min(HEIGHT, self.rect.bottom)

        # Blink while invulnerable
        if self.is_invulnerable():
            if pygame.time.get_ticks() // 100 % 2 == 0:
                self.image.set_alpha(0)
            else:
                self.image.set_alpha(255)
        else:
            self.image.set_alpha(255)

    def start_invulnerability(self):
        """Start 1.5 seconds of invulnerability."""
        self.invulnerable_until = pygame.time.get_ticks() + 1500

    def is_invulnerable(self):
        """Check whether the player is currently invulnerable."""
        return pygame.time.get_ticks() < self.invulnerable_until

    def shoot(self):
        """플레이어 위쪽 가운데에서 출발하는 총알 하나를 만들어 돌려준다."""
        return Bullet(self.rect.centerx, self.rect.top)



class Bullet(pygame.sprite.Sprite):
    """플레이어가 쏜 총알. 위로 날아간다."""

    def __init__(self, x, y):
        super().__init__()
        self.image = load_frame(*BULLET_FRAME)
        self.rect = self.image.get_rect(midbottom=(x, y))

    def update(self):
        # TODO(F2): 매 프레임 BULLET_SPEED 만큼 위로 움직이게 할 것.
        #           총알이 화면 위로 완전히 나가면 self.kill() 로 없앨 것.
        self.rect.y -= BULLET_SPEED

        #화면 위쪽으로 완전히 나가면 제거
        if self.rect.bottom < 0:
            self.kill()


class Enemy(pygame.sprite.Sprite):
    """화면 위에서 나타나 아래로 내려오는 적. 세 종류 중 하나가 무작위로 나온다."""

    def __init__(self):
        super().__init__()
        self.image = load_frame(*random.choice(ENEMY_FRAMES))
        x = random.randint(0, WIDTH - self.image.get_width())
        self.rect = self.image.get_rect(bottomleft=(x, 0))
        self.speed = random.randint(ENEMY_SPEED_MIN, ENEMY_SPEED_MAX)

    def update(self):
        self.rect.y += self.speed
class Explosion(pygame.sprite.Sprite):
    """적 처치 시 표시되는 폭발 이펙트."""

    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((60, 60), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(x, y))
        self.frame = 0  # 애니메이션 진행 단계
        self.update()

    def update(self):
        self.image.fill((0, 0, 0, 0))  # 이전 그림 제거
        self.frame += 1
        radius = self.frame * 2  # 폭발 반경 증가

        if self.frame >= 15:
            self.kill()  # 애니메이션 종료 후 제거
            return

        # 프레임이 진행될수록 폭발 투명도 감소
        alpha = max(0, 255 - int(self.frame / 15 * 255))

        # 주황색 외곽과 노란색 내부를 투명하게 그리기
        pygame.draw.circle(self.image, (255, 100, 0, alpha), (30, 30), radius)
        pygame.draw.circle(self.image, (255, 220, 0, alpha), (30, 30), radius // 2)